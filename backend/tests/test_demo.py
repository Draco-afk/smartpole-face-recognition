"""Demo mode: the public website lets visitors look around but not change who can log in or upload faces."""
import pytest

from app import config
from app.models import Alert, Person

BLOCKED = "ปิดไว้ในเว็บสาธิต"


def auth(tok: str) -> dict:
    return {"Authorization": f"Bearer {tok}"}


@pytest.fixture
def demo(monkeypatch):
    monkeypatch.setattr(config, "DEMO_MODE", True)


def test_public_config_local_lists_three(client):
    r = client.get("/api/public-config")
    assert r.status_code == 200
    body = r.json()
    assert body["demo_mode"] is False
    assert body["demo_logins"] == [
        {"role": "admin", "username": "admin", "password": config.SEED_PASSWORDS["admin"]},
        {"role": "executive", "username": "executive", "password": config.SEED_PASSWORDS["executive"]},
        {"role": "security", "username": "security", "password": config.SEED_PASSWORDS["security"]},
    ]


def test_seed_passwords_default_to_todays_demo_passwords():
    assert config.SEED_PASSWORDS == {"admin": "admin123", "executive": "exec123", "security": "security123"}


def test_public_config_demo_hides_admin(client, demo):
    body = client.get("/api/public-config").json()
    assert body["demo_mode"] is True
    assert [x["username"] for x in body["demo_logins"]] == ["executive", "security"]
    assert config.SEED_PASSWORDS["admin"] not in [x["password"] for x in body["demo_logins"]]


def test_demo_blocks_photo_upload(client, seeded, token, db, demo):
    pid = db.query(Person).first().person_id
    r = client.post(f"/api/persons/{pid}/photo", files={"file": ("face.jpg", b"\xff\xd8fake", "image/jpeg")},
                    headers=auth(token("admin")))
    assert r.status_code == 403
    assert r.json()["detail"] == BLOCKED


def test_demo_blocks_user_changes(client, seeded, token, demo):
    h = auth(token("admin"))
    new = {"username": "someone", "full_name": "Someone", "role": "security", "password": "secret123"}
    assert client.post("/api/users", json=new, headers=h).status_code == 403
    assert client.put("/api/users/2", json={**new, "username": "executive"}, headers=h).status_code == 403
    r = client.delete("/api/users/3", headers=h)
    assert r.status_code == 403
    assert r.json()["detail"] == BLOCKED


def test_demo_still_lists_users_and_edits_person_text(client, seeded, token, db, demo):
    h = auth(token("admin"))
    assert client.get("/api/users", headers=h).status_code == 200
    p = db.query(Person).first()
    r = client.put(f"/api/persons/{p.person_id}", json={"full_name": "Renamed", "category": p.category, "note": "x"}, headers=h)
    assert r.status_code == 200


def test_demo_allows_ack(client, seeded, token, db, demo):
    a = Alert(person_id=db.query(Person).first().person_id, camera_id=1, similarity=0.9)
    db.add(a)
    db.commit()
    r = client.post(f"/api/alerts/{a.alert_id}/ack", headers=auth(token("security")))
    assert r.status_code == 200
    assert r.json()["is_acknowledged"] is True
