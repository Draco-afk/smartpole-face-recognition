"""Findings from the whole-branch review, each pinned by a test that failed first."""
import pytest

from app import config, push
from app.models import PushSubscription


def auth(tok: str) -> dict:
    return {"Authorization": f"Bearer {tok}"}


# ---------------------------------------------------------------- Critical 1: the web-app route served any file
@pytest.mark.skipif(not (config.FRONTEND_DIST / "index.html").exists(), reason="needs a built frontend/dist")
@pytest.mark.parametrize("path", ["/..%2F..%2Fbackend/app/config.py", "/%2e%2e/%2e%2e/backend/app/config.py", "/..%2F..%2Fbackend/vapid.json"])
def test_spa_never_serves_files_outside_dist(client, path):
    r = client.get(path)
    assert "JWT_SECRET" not in r.text and "private_key" not in r.text
    assert r.headers["content-type"].startswith("text/html")  # the app's index.html, as for any unknown page


@pytest.mark.skipif(not (config.FRONTEND_DIST / "index.html").exists(), reason="needs a built frontend/dist")
def test_spa_still_serves_its_own_files(client):
    assert client.get("/manifest.json").headers["content-type"].startswith("application/json")


# ---------------------------------------------------------------- Important 5: only real push services, with a timeout
@pytest.mark.parametrize("endpoint", ["https://10.0.0.5/push", "https://evil.example/fcm.googleapis.com/x",
                                      "https://fcm.googleapis.com.evil.example/x", "https://localhost/x"])
def test_subscribe_refuses_hosts_that_are_not_push_services(client, seeded, token, db, endpoint):
    body = {"subscription": {"endpoint": endpoint, "keys": {"p256dh": "B", "auth": "a"}}, "categories": "blacklist"}
    assert client.post("/api/push/subscribe", json=body, headers=auth(token("security"))).status_code == 422
    assert db.query(PushSubscription).count() == 0


@pytest.mark.parametrize("endpoint", ["https://fcm.googleapis.com/fcm/send/abc", "https://web.push.apple.com/QH1",
                                      "https://updates.push.services.mozilla.com/wpush/v2/x", "https://wns2-par02p.notify.windows.com/w/?token=x"])
def test_subscribe_accepts_real_push_services(client, seeded, token, endpoint):
    body = {"subscription": {"endpoint": endpoint, "keys": {"p256dh": "B", "auth": "a"}}, "categories": "blacklist"}
    assert client.post("/api/push/subscribe", json=body, headers=auth(token("security"))).status_code == 200


def capture_webpush(monkeypatch) -> list[dict]:
    calls = []

    class Resp:
        status_code = 201

    def fake(**kw):
        calls.append(kw)
        return Resp()
    monkeypatch.setattr(push, "webpush", fake)
    return calls


SUB = PushSubscription(endpoint="https://fcm.googleapis.com/fcm/send/x", p256dh="B", auth="a", categories="blacklist")


def test_send_one_never_waits_forever(monkeypatch):
    calls = capture_webpush(monkeypatch)
    push.send_one(SUB, {"category": "vip", "title": "t", "body": "b"})
    assert calls[0]["timeout"] == 10


# ---------------------------------------------------------------- Important 6: Blacklist must wake a dozing phone
def test_blacklist_push_is_high_urgency(monkeypatch):
    calls = capture_webpush(monkeypatch)
    push.send_one(SUB, {"category": "blacklist", "title": "t", "body": "b"})
    push.send_one(SUB, {"category": "vip", "title": "t", "body": "b"})
    assert calls[0]["headers"] == {"Urgency": "high"}
    assert calls[1]["headers"] == {"Urgency": "normal"}
