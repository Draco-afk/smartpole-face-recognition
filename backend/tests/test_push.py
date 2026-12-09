import os
from datetime import datetime, timedelta

from app.config import JWT_HOURS
from app.models import PushSubscription


def auth(tok: str) -> dict:
    return {"Authorization": f"Bearer {tok}"}


def sub(endpoint: str = "https://fcm.googleapis.com/fcm/send/abc") -> dict:
    return {"endpoint": endpoint, "keys": {"p256dh": "BPublicKeyFromTheBrowser", "auth": "AuthSecret"}}


def test_key_returns_public_key(client, seeded, token):
    r = client.get("/api/push/key", headers=auth(token("security")))
    assert r.status_code == 200
    assert r.json() == {"available": True, "public_key": os.environ["VAPID_PUBLIC_KEY"]}


def test_subscribe_upserts_by_endpoint(client, seeded, token, db):
    h = auth(token("security"))
    assert client.post("/api/push/subscribe", json={"subscription": sub(), "categories": "blacklist"}, headers=h).status_code == 200
    assert client.post("/api/push/subscribe", json={"subscription": sub(), "categories": "blacklist,vip"}, headers=h).status_code == 200
    rows = db.query(PushSubscription).all()
    assert len(rows) == 1
    assert rows[0].categories == "blacklist,vip"


def test_subscribe_sets_expiry_from_token(client, seeded, token, db):
    r = client.post("/api/push/subscribe", json={"subscription": sub(), "categories": "blacklist"}, headers=auth(token("security")))
    assert r.json()["ok"] is True
    row = db.query(PushSubscription).one()
    expected = datetime.now() + timedelta(hours=JWT_HOURS)
    assert abs((row.expires_at - expected).total_seconds()) < 60
    assert datetime.fromisoformat(r.json()["expires_at"]) == row.expires_at


def test_unsubscribe_only_own(client, seeded, token, db):
    theirs = sub("https://fcm.googleapis.com/fcm/send/executive-phone")
    client.post("/api/push/subscribe", json={"subscription": theirs, "categories": "blacklist"}, headers=auth(token("executive")))
    r = client.request("DELETE", "/api/push/subscribe", json={"endpoint": theirs["endpoint"]}, headers=auth(token("security")))
    assert r.status_code == 200
    assert db.query(PushSubscription).filter_by(endpoint=theirs["endpoint"]).count() == 1


def test_unsubscribe_own_deletes(client, seeded, token, db):
    h = auth(token("security"))
    client.post("/api/push/subscribe", json={"subscription": sub(), "categories": "blacklist"}, headers=h)
    assert client.request("DELETE", "/api/push/subscribe", json={"endpoint": sub()["endpoint"]}, headers=h).json() == {"ok": True}
    assert db.query(PushSubscription).count() == 0


def test_subscribe_requires_login(client, seeded):
    assert client.post("/api/push/subscribe", json={"subscription": sub(), "categories": "blacklist"}).status_code == 401


def test_subscribe_rejects_non_https_endpoint(client, seeded, token, db):
    # the server POSTs to this address later, so it must be a real push service, not an internal URL
    r = client.post("/api/push/subscribe", json={"subscription": sub("http://127.0.0.1:8000/api/admin"), "categories": "blacklist"},
                    headers=auth(token("security")))
    assert r.status_code == 422
    assert db.query(PushSubscription).count() == 0


def test_test_push_goes_to_own_live_subscriptions_only(client, seeded, token, db, monkeypatch):
    from app import push
    calls = []
    monkeypatch.setattr(push, "send_one", lambda s, payload: calls.append((s.endpoint, payload["title"])) or 201)
    mine, gone, theirs = (sub(f"https://fcm.googleapis.com/fcm/send/{n}") for n in ("mine", "gone", "theirs"))
    client.post("/api/push/subscribe", json={"subscription": mine, "categories": "blacklist"}, headers=auth(token("security")))
    client.post("/api/push/subscribe", json={"subscription": gone, "categories": "blacklist"}, headers=auth(token("security")))
    client.post("/api/push/subscribe", json={"subscription": theirs, "categories": "blacklist"}, headers=auth(token("executive")))
    db.query(PushSubscription).filter_by(endpoint=gone["endpoint"]).update({"expires_at": datetime.now() - timedelta(minutes=1)})
    db.commit()
    r = client.post("/api/push/test", headers=auth(token("security")))
    assert r.json() == {"sent": 1}
    assert calls == [(mine["endpoint"], "ทดสอบการแจ้งเตือน")]


def test_test_push_503_without_pywebpush(client, seeded, token, monkeypatch):
    from app import push
    monkeypatch.setattr(push, "AVAILABLE", False)
    r = client.post("/api/push/test", headers=auth(token("security")))
    assert r.status_code == 503
    assert r.json()["detail"] == "ระบบแจ้งเตือนยังไม่พร้อมใช้งานบนเซิร์ฟเวอร์นี้"


# ---------------------------------------------------------------- Task 11: Push on new alerts
from app.config import PIPELINE_API_KEY  # noqa: E402
from app.fakevec import person_vector  # noqa: E402
from app.models import Alert, User  # noqa: E402

PIPE = {"X-API-Key": PIPELINE_API_KEY}


def add_sub(db, username: str, categories: str, expires_at: datetime | None = None, name: str | None = None) -> str:
    endpoint = f"https://fcm.googleapis.com/fcm/send/{name or username}"
    user = db.query(User).filter_by(username=username).one()
    db.add(PushSubscription(user_id=user.user_id, endpoint=endpoint, p256dh="k", auth="a", categories=categories,
                            expires_at=expires_at or datetime.now() + timedelta(hours=1)))
    db.commit()
    return endpoint


def face(client, person: int, camera_id: int = 1):
    return client.post("/api/ingest/face", headers=PIPE,
                       json={"camera_id": camera_id, "track_id": f"t{person}", "embedding": person_vector(person)})


def record_sends(monkeypatch, status: int = 201) -> list:
    from app import push
    calls = []
    monkeypatch.setattr(push, "send_one", lambda s, payload: calls.append((s.endpoint, payload)) or status)
    return calls


def test_payload_has_no_image_urls():
    from app import push
    alert = {"alert_id": 7, "similarity": 0.9, "detected_at": datetime(2026, 12, 9, 18, 54),
             "snapshot_url": "/media/snapshots/a_face.jpg", "frame_url": "/media/snapshots/a_frame.jpg",
             "person": {"full_name": "Blacklist One", "category": "blacklist", "photo_url": "/media/faces/p.jpg"},
             "camera": {"camera_name": "CAM 1", "location": "gate left", "direction": "in"}}
    p = push.build_payload(alert)
    assert p == {"title": "พบบุคคลในรายชื่อ Blacklist", "body": "Blacklist One · CAM 1 · 18:54 น.",
                 "url": "/m/alerts/7", "tag": "alert-7", "category": "blacklist", "alert_id": 7}
    assert not any("/media/" in str(v) for v in p.values())


def test_blacklist_alert_pushes_to_blacklist_subscribers(client, seeded, db, monkeypatch):
    calls = record_sends(monkeypatch)
    endpoint = add_sub(db, "security", "blacklist")
    assert face(client, 1).json()["matched"] is True
    assert [c[0] for c in calls] == [endpoint]
    assert calls[0][1]["title"] == "พบบุคคลในรายชื่อ Blacklist"


def test_vip_alert_skips_blacklist_only_subs(client, seeded, db, monkeypatch):
    calls = record_sends(monkeypatch)
    add_sub(db, "security", "blacklist")
    wants_vip = add_sub(db, "executive", "blacklist,vip")
    assert face(client, 2).json()["matched"] is True
    assert [c[0] for c in calls] == [wants_vip]


def test_expired_subscription_skipped(client, seeded, db, monkeypatch):
    calls = record_sends(monkeypatch)
    add_sub(db, "security", "blacklist", expires_at=datetime.now() - timedelta(minutes=1))
    face(client, 1)
    assert calls == []


def test_gone_subscription_deleted(client, seeded, db, monkeypatch):
    record_sends(monkeypatch, status=410)
    endpoint = add_sub(db, "security", "blacklist")
    face(client, 1)
    db.expire_all()
    assert db.query(PushSubscription).filter_by(endpoint=endpoint).count() == 0


def test_push_failure_does_not_break_ingest(client, seeded, db, monkeypatch):
    from app import push

    def boom(s, payload):
        raise RuntimeError("push service down")
    monkeypatch.setattr(push, "send_one", boom)
    add_sub(db, "security", "blacklist")
    r = face(client, 1)
    assert r.status_code == 200
    assert r.json()["matched"] is True
    assert db.query(Alert).count() == 1


def test_cooldown_means_one_push(client, seeded, db, monkeypatch):
    calls = record_sends(monkeypatch)
    add_sub(db, "security", "blacklist")
    face(client, 1, camera_id=1)
    assert face(client, 1, camera_id=2).json()["reason"] == "cooldown"
    assert len(calls) == 1
