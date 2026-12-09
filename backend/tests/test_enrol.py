"""Watchlist enrolment: who may change the list, the live-scan upload, consent, and replacing old faces.
The server-side face check is faked, so no real faces are needed (or stored)."""
import re

import pytest

import app.main as main
from app import config
from app.faces import FaceModelMissing, Verdict
from app.models import FaceConsent, FaceEmbedding, FaceImage, Person, User

TUNNEL = {"cf-connecting-ip": "203.0.113.9"}
NEED_CONSENT = "ต้องยืนยันว่าได้รับความยินยอมจากเจ้าของใบหน้าแล้ว"
NEW = {"full_name": "Scan Person", "category": "blacklist", "note": ""}


def auth(tok, extra=None):
    return {"Authorization": f"Bearer {tok}", **(extra or {})}


@pytest.fixture(autouse=True)
def no_demo(monkeypatch):
    monkeypatch.setattr(config, "DEMO_MODE", False)


@pytest.fixture
def fake_check(monkeypatch):
    """b"bad…" fails, b"two…" has two faces, anything else passes with sharpness = its last byte."""
    def check(data: bytes) -> Verdict:
        if data.startswith(b"bad"):
            return Verdict(False, "ภาพเบลอ อยู่นิ่งๆ สักครู่")
        if data.startswith(b"two"):
            return Verdict(False, "พบมากกว่าหนึ่งใบหน้า ให้มีคนเดียวในกล้อง")
        return Verdict(True, "ภาพนี้ใช้ได้", float(data[-1]))
    monkeypatch.setattr(main.faces, "check_jpeg", check)
    return check


def frames(sharp=(20, 90, 40, 10, 30), bad=0):
    out = [("files", (f"f{k}.jpg", b"good" + bytes([s]), "image/jpeg")) for k, s in enumerate(sharp)]
    for k in range(bad):
        out[k] = ("files", (f"f{k}.jpg", b"bad", "image/jpeg"))
    return out


def blacklist_id(db):
    return db.query(Person).filter_by(category="blacklist").one().person_id


def scan(client, pid, headers, consent="true", files=None):
    return client.post(f"/api/persons/{pid}/scan", files=files or frames(), data={"consent": consent}, headers=headers)


# ---------------------------------------------------------------- who may change the watchlist
def test_security_cannot_change_watchlist(client, seeded, token, db, media_dir, fake_check):
    h, pid = auth(token("security")), blacklist_id(db)
    one = {"file": ("f.jpg", b"good\x10", "image/jpeg")}
    assert client.post("/api/persons", json=NEW, headers=h).status_code == 403
    assert client.put(f"/api/persons/{pid}", json=NEW, headers=h).status_code == 403
    assert client.delete(f"/api/persons/{pid}", headers=h).status_code == 403
    assert client.post(f"/api/persons/{pid}/photo", files=one, data={"consent": "true"}, headers=h).status_code == 403
    assert scan(client, pid, h).status_code == 403
    assert client.post("/api/persons/scan-check", files=one, headers=h).status_code == 403
    assert db.query(FaceImage).count() == 0


@pytest.mark.parametrize("extra", [{}, TUNNEL], ids=["laptop", "through-link"])
def test_executive_manages_watchlist(client, seeded, token, media_dir, fake_check, extra):
    h = auth(token("executive"), extra)
    r = client.post("/api/persons", json=NEW, headers=h)
    assert r.status_code == 200
    pid = r.json()["person_id"]
    assert client.put(f"/api/persons/{pid}", json={**NEW, "note": "x"}, headers=h).status_code == 200
    assert scan(client, pid, h).status_code == 200
    assert client.delete(f"/api/persons/{pid}", headers=h).status_code == 200


# ---------------------------------------------------------------- live scan
def test_scan_needs_consent(client, seeded, token, db, media_dir, fake_check):
    h, pid = auth(token("executive")), blacklist_id(db)
    for consent in (None, "false"):
        data = {} if consent is None else {"consent": consent}
        r = client.post(f"/api/persons/{pid}/scan", files=frames(), data=data, headers=h)
        assert (r.status_code, r.json()["detail"]) == (400, NEED_CONSENT)
    assert list((media_dir / "faces").iterdir()) == []
    assert db.query(FaceImage).count() == 0


def test_scan_replaces_old_face(client, seeded, token, db, media_dir, fake_check):
    pid = blacklist_id(db)
    (media_dir / "faces" / "old_photo.jpg").write_bytes(b"old")
    (media_dir / "faces" / "old_scan.jpg").write_bytes(b"old")
    p = db.get(Person, pid)
    p.photo_path = "faces/old_photo.jpg"
    p.images.append(FaceImage(path="faces/old_scan.jpg"))
    db.commit()

    r = scan(client, pid, auth(token("executive")))
    assert r.status_code == 200
    assert r.json()["embedding_count"] == 0

    db.expire_all()
    p = db.get(Person, pid)
    assert db.query(FaceEmbedding).filter_by(person_id=pid).count() == 0
    assert not (media_dir / "faces" / "old_photo.jpg").exists()
    assert not (media_dir / "faces" / "old_scan.jpg").exists()
    paths = [i.path for i in p.images]
    assert len(paths) == 5 and all(re.fullmatch(rf"faces/{pid}_[0-9a-f]{{8}}_{k}\.jpg", x) for k, x in enumerate(paths))
    assert all((media_dir / x).exists() for x in paths)
    assert p.photo_path == paths[1]  # the fake rates frame 1 sharpest (90)
    assert (media_dir / p.photo_path).read_bytes() == b"good" + bytes([90])
    consent = db.query(FaceConsent).one()
    exec_id = db.query(User).filter_by(username="executive").one().user_id
    assert (consent.person_id, consent.method, consent.user_id) == (pid, "scan", exec_id)


def test_scan_refuses_when_server_check_fails(client, seeded, token, db, media_dir, fake_check):
    pid = blacklist_id(db)
    r = scan(client, pid, auth(token("executive")), files=frames(bad=3))
    assert (r.status_code, r.json()["detail"]) == (400, "ภาพที่ผ่านเกณฑ์มีไม่พอ สแกนใหม่อีกครั้ง")
    db.expire_all()
    assert db.get(Person, pid).photo_path is None
    assert db.query(FaceEmbedding).filter_by(person_id=pid).count() == 1
    assert list((media_dir / "faces").iterdir()) == []
    assert db.query(FaceConsent).count() == 0


@pytest.mark.parametrize("n", [2, 6])
def test_scan_needs_three_to_five_frames(client, seeded, token, db, media_dir, fake_check, n):
    r = scan(client, blacklist_id(db), auth(token("executive")), files=frames(sharp=tuple(range(10, 10 + n))))
    assert r.status_code == 400


def test_scan_check_rejects_non_images_and_big_files(client, seeded, token, media_dir, fake_check):
    h = auth(token("executive"))
    text = client.post("/api/persons/scan-check", files={"file": ("a.txt", b"hi", "text/plain")}, headers=h)
    assert text.status_code == 400
    big = client.post("/api/persons/scan-check", files={"file": ("a.jpg", b"good" + b"x" * (3 * 1024 * 1024), "image/jpeg")}, headers=h)
    assert (big.status_code, big.json()["detail"]) == (400, "ภาพต้องมีขนาดไม่เกิน 2 MB")
    ok = client.post("/api/persons/scan-check", files={"file": ("a.jpg", b"good\x50", "image/jpeg")}, headers=h)
    assert ok.json() == {"ok": True, "reason": "ภาพนี้ใช้ได้"}
    assert list((media_dir / "faces").iterdir()) == []  # checked frames are never stored


def test_scan_check_without_model(client, seeded, token, monkeypatch):
    def missing(data):
        raise FaceModelMissing("x")
    monkeypatch.setattr(main.faces, "check_jpeg", missing)
    r = client.post("/api/persons/scan-check", files={"file": ("a.jpg", b"good", "image/jpeg")}, headers=auth(token("executive")))
    assert (r.status_code, r.json()["detail"]) == (503, "ยังไม่มีไฟล์โมเดลตรวจจับใบหน้า ใช้ปุ่มอัปโหลดไฟล์แทนได้")


# ---------------------------------------------------------------- file upload (fallback)
def test_upload_needs_consent_and_one_face(client, seeded, token, db, media_dir, fake_check, monkeypatch):
    h, pid = auth(token("executive")), blacklist_id(db)

    def upload(body, consent="true"):
        return client.post(f"/api/persons/{pid}/photo", files={"file": ("f.jpg", body, "image/jpeg")}, data={"consent": consent}, headers=h)

    assert (upload(b"good\x10", consent="false").status_code, db.query(FaceConsent).count()) == (400, 0)
    two = upload(b"two faces")
    assert (two.status_code, two.json()["detail"]) == (400, "พบมากกว่าหนึ่งใบหน้า ให้มีคนเดียวในกล้อง")
    ok = upload(b"good\x10")
    assert ok.status_code == 200 and ok.json()["embedding_count"] == 0
    assert db.query(FaceConsent).one().method == "upload"

    def missing(data):
        raise FaceModelMissing("x")
    monkeypatch.setattr(main.faces, "check_jpeg", missing)
    assert upload(b"anything").status_code == 200  # without YuNet the AI pipeline still decides


def test_delete_person_removes_face_files(client, seeded, token, db, media_dir, fake_check):
    h, pid = auth(token("executive")), blacklist_id(db)
    assert scan(client, pid, h).status_code == 200
    assert len(list((media_dir / "faces").iterdir())) == 5
    assert client.delete(f"/api/persons/{pid}", headers=h).status_code == 200
    assert list((media_dir / "faces").iterdir()) == []
    assert db.query(FaceConsent).count() == 1  # the consent record outlives the face


def test_demo_mode_still_blocks_face_upload(client, seeded, token, db, media_dir, fake_check, monkeypatch):
    monkeypatch.setattr(config, "DEMO_MODE", True)
    h, pid = auth(token("executive")), blacklist_id(db)
    assert scan(client, pid, h).status_code == 403
    one = {"file": ("f.jpg", b"good\x10", "image/jpeg")}
    assert client.post(f"/api/persons/{pid}/photo", files=one, data={"consent": "true"}, headers=h).status_code == 403


# ---------------------------------------------------------------- what the AI pipeline sees
def watchlist(client):
    return {p["person_id"]: p for p in client.get("/api/ingest/watchlist", headers={"X-API-Key": config.PIPELINE_API_KEY}).json()}


def test_watchlist_lists_every_scanned_image(client, seeded, token, db, media_dir, fake_check):
    pid = blacklist_id(db)
    assert scan(client, pid, auth(token("executive"))).status_code == 200
    item = watchlist(client)[pid]
    paths = [i.path for i in db.get(Person, pid).images]
    assert item["photo_urls"] == [f"/media/{x}" for x in paths]
    assert item["embedding_count"] == 0


def test_watchlist_falls_back_to_photo_url(client, seeded, db):
    old, empty = db.query(Person).order_by(Person.person_id).all()[:2]
    old.photo_path = "faces/1_registered.jpg"
    db.commit()
    items = watchlist(client)
    assert items[old.person_id]["photo_urls"] == ["/media/faces/1_registered.jpg"]
    assert items[empty.person_id]["photo_urls"] == []
