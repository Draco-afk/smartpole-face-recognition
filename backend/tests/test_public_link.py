"""The laptop's public link (Cloudflare tunnel) and other machines get a locked-down app:
no admin, no camera images, no pipeline input. The laptop itself (loopback) keeps everything."""
import asyncio
import json

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from app import config
from app.db import SessionLocal
from app.frames import frames
from app.models import Camera
from app.main import app
from app.models import Alert, Person
from app.realtime import Hub

TUNNEL = {"cf-connecting-ip": "203.0.113.9"}  # Cloudflare adds this to every request through the tunnel
LOCAL_ONLY = "ใช้ได้เฉพาะบนเครื่องที่ติดตั้งระบบ"


def auth(tok: str, extra: dict | None = None) -> dict:
    return {"Authorization": f"Bearer {tok}", **(extra or {})}


@pytest.fixture
def alert_with_images(seeded, db):
    p = db.query(Person).filter_by(category="blacklist").one()
    p.photo_path = "faces/1_registered.jpg"
    a = Alert(person_id=p.person_id, camera_id=1, similarity=0.9, snapshot_path="snapshots/a_face.jpg", frame_path="snapshots/a_frame.jpg")
    db.add(a)
    db.commit()
    return a.alert_id


# ---------------------------------------------------------------- who counts as public
def test_laptop_sees_all_demo_logins(client):
    body = client.get("/api/public-config").json()
    assert body["demo_mode"] is False
    assert [x["username"] for x in body["demo_logins"]] == ["admin", "executive", "security"]


def test_tunnel_login_page_shows_only_the_view_only_account(client):
    # executives can change the watchlist through the link, so their password is not printed there (user, 10 Dec)
    body = client.get("/api/public-config", headers=TUNNEL).json()
    assert body["demo_mode"] is True
    assert [x["username"] for x in body["demo_logins"]] == ["security"]
    assert config.SEED_PASSWORDS["executive"] not in [x["password"] for x in body["demo_logins"]]


def test_executive_can_still_sign_in_through_the_link(client, seeded):
    # only the hint is hidden: the presenter types the executive password themself
    r = client.post("/api/auth/login", json={"username": "executive", "password": "pw"}, headers=TUNNEL)
    assert r.status_code == 200


def test_other_machine_on_wifi_counts_as_public():
    lan = TestClient(app, client=("192.168.1.50", 50000))
    assert [x["username"] for x in lan.get("/api/public-config").json()["demo_logins"]] == ["security"]


# ---------------------------------------------------------------- admin stays on the laptop
def test_tunnel_refuses_admin_login(client, seeded):
    r = client.post("/api/auth/login", json={"username": "admin", "password": "pw"}, headers=TUNNEL)
    assert r.status_code == 403
    assert LOCAL_ONLY in r.json()["detail"]


def test_tunnel_allows_security_login(client, seeded):
    assert client.post("/api/auth/login", json={"username": "security", "password": "pw"}, headers=TUNNEL).status_code == 200


def test_tunnel_refuses_admin_token(client, seeded, token):
    assert client.get("/api/users", headers=auth(token("admin"), TUNNEL)).status_code == 403
    assert client.get("/api/users", headers=auth(token("admin"))).status_code == 200


def test_tunnel_admin_still_cannot_upload(client, seeded, token, db, monkeypatch):
    # executives may enrol faces through the link (tests/test_enrol.py); the admin account stays laptop-only
    monkeypatch.setattr(config, "DEMO_MODE", False)
    pid = db.query(Person).first().person_id
    r = client.post(f"/api/persons/{pid}/photo", files={"file": ("f.jpg", b"\xff\xd8x", "image/jpeg")}, headers=auth(token("admin"), TUNNEL))
    assert r.status_code == 403


# ---------------------------------------------------------------- no camera images leave the laptop
def test_tunnel_gets_alerts_without_camera_images(client, alert_with_images, token):
    item = client.get("/api/alerts", headers=auth(token("security"), TUNNEL)).json()["items"][0]
    assert item["snapshot_url"] is None
    assert item["frame_url"] is None
    # the watchlist photo is shown through the link (user's choice, 10 Dec); it loads with ?token= below
    assert item["person"]["photo_url"] == "/media/faces/1_registered.jpg"
    assert item["person"]["full_name"] == "Blacklist One"


@pytest.mark.parametrize("who,status", [(None, 403), ("garbage", 403), ("admin", 403), ("security", 200), ("executive", 200)])
def test_tunnel_face_photo_needs_token(client, seeded, token, media_dir, who, status):
    (media_dir / "faces" / "1_registered.jpg").write_bytes(b"JPEG face")
    tok = None if who is None else ("garbage" if who == "garbage" else token(who))
    url = "/media/faces/1_registered.jpg" + (f"?token={tok}" if tok else "")
    assert client.get(url, headers=TUNNEL).status_code == status


def test_tunnel_camera_images_stay_blocked_with_token(client, seeded, token, media_dir):
    (media_dir / "snapshots" / "a_face.jpg").write_bytes(b"JPEG cam")
    r = client.get(f"/media/snapshots/a_face.jpg?token={token('security')}", headers=TUNNEL)
    assert r.status_code == 403


def test_laptop_still_gets_image_links(client, alert_with_images, token):
    item = client.get("/api/alerts", headers=auth(token("security"))).json()["items"][0]
    assert item["snapshot_url"] == "/media/snapshots/a_face.jpg"
    assert item["person"]["photo_url"] == "/media/faces/1_registered.jpg"


@pytest.mark.parametrize("path", ["/media/faces/1_registered.jpg", "/api/cameras/1/latest.jpg?token=x", "/docs", "/openapi.json"])
def test_tunnel_cannot_fetch_images_or_api_docs(client, path):
    r = client.get(path, headers=TUNNEL)
    assert r.status_code == 403


def test_tunnel_cannot_send_camera_data(client, seeded):
    r = client.post("/api/ingest/heartbeat", json={"camera_id": 1}, headers={"X-API-Key": config.PIPELINE_API_KEY, **TUNNEL})
    assert r.status_code == 403


def test_tunnel_cannot_open_live_video(client, seeded, token):
    frames.put(1, b"\xff\xd8jpeg")  # a frame waiting, so an open socket answers at once instead of hanging the test
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect(f"/ws/video?token={token('security')}&cams=1", headers=TUNNEL) as ws:
            ws.receive_bytes()


def test_ack_through_tunnel_keeps_images_for_the_laptop(client, alert_with_images, token, monkeypatch):
    sent = []

    async def capture(event, data):
        sent.append((event, data))
    monkeypatch.setattr("app.main.hub.broadcast", capture)
    r = client.post(f"/api/alerts/{alert_with_images}/ack", headers=auth(token("security"), TUNNEL))
    assert r.status_code == 200
    assert r.json()["snapshot_url"] is None              # the phone's own answer has no images
    assert sent[0][1]["snapshot_url"] == "/media/snapshots/a_face.jpg"  # the laptop's live list keeps them


# ---------------------------------------------------------------- live events
class FakeSocket:
    def __init__(self):
        self.got = []

    async def accept(self):
        pass

    async def send_text(self, text):
        self.got.append(json.loads(text))


def test_hub_strips_images_only_for_public_sockets():
    hub, laptop, phone = Hub(), FakeSocket(), FakeSocket()

    async def run():
        await hub.connect(laptop, public=False)
        await hub.connect(phone, public=True)
        await hub.broadcast("alert", {"snapshot_url": "/media/a.jpg", "person": {"photo_url": "/media/p.jpg", "full_name": "X"}})
    asyncio.run(run())
    assert laptop.got[0]["data"]["snapshot_url"] == "/media/a.jpg"
    assert phone.got[0]["data"]["snapshot_url"] is None
    assert phone.got[0]["data"]["person"] == {"photo_url": "/media/p.jpg", "full_name": "X"}


# ---------------------------------------------------------------- the login secret
def test_jwt_secret_is_made_once_and_kept(tmp_path):
    f = tmp_path / "jwt_secret.txt"
    first = config.local_secret(f)
    assert len(first) >= 32
    assert config.local_secret(f) == first
    assert first != "change-this-secret-before-deploy"


def test_tunnel_hides_camera_addresses(client, seeded, token):
    # rtsp addresses often carry the camera's own user name and password
    with SessionLocal() as db:
        db.get(Camera, 1).rtsp_url = "rtsp://admin:cam-pass@192.168.1.101:554/stream1"
        db.commit()
    auth = {"Authorization": f"Bearer {token('security')}"}
    through_link = client.get("/api/cameras", headers={**auth, **TUNNEL}).json()
    on_laptop = client.get("/api/cameras", headers=auth).json()
    assert through_link and all(c["rtsp_url"] is None for c in through_link)
    assert any(c["rtsp_url"] for c in on_laptop)


@pytest.mark.parametrize("path", [
    "/media/faces/%2e%2e/snapshots/a_face.jpg", "/media/faces/..%5Csnapshots%5Ca_face.jpg",
    # Windows drive letters: Starlette joins faces + "C:" into "C:snapshots", which lands next to faces/
    "/media/faces/C:/snapshots/a_face.jpg", "/media/faces/C:snapshots/a_face.jpg",
    "/media/faces/c:/snapshots/a_face.jpg", "/media/faces/C%3A/snapshots/a_face.jpg",
])
def test_face_photo_token_cannot_climb_to_camera_images(client, seeded, token, media_dir, path):
    (media_dir / "snapshots" / "a_face.jpg").write_bytes(b"JPEG cam")
    assert client.get(f"{path}?token={token('security')}", headers=TUNNEL).status_code == 403
