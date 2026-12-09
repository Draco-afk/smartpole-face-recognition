import os
from datetime import datetime, timedelta

from app.config import JWT_HOURS
from app.models import PushSubscription


def auth(tok: str) -> dict:
    return {"Authorization": f"Bearer {tok}"}


def sub(endpoint: str = "https://push.example.test/send/abc") -> dict:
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
    theirs = sub("https://push.example.test/send/executive-phone")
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
    mine, gone, theirs = (sub(f"https://push.example.test/send/{n}") for n in ("mine", "gone", "theirs"))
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
