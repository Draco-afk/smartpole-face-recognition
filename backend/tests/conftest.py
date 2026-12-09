"""Test setup: a throw-away SQLite file and a fixed VAPID pair, set before the app is imported."""
import base64
import json
import os
import tempfile
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat


def _b64(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


_key = ec.generate_private_key(ec.SECP256R1())
os.environ["DATABASE_URL"] = f"sqlite:///{Path(tempfile.mkdtemp()) / 't.db'}"
os.environ["JWT_SECRET"] = "test-secret"  # otherwise config makes backend/jwt_secret.txt
os.environ["VAPID_PUBLIC_KEY"] = _b64(_key.public_key().public_bytes(Encoding.X962, PublicFormat.UncompressedPoint))
os.environ["VAPID_PRIVATE_KEY"] = _b64(_key.private_numbers().private_value.to_bytes(32, "big"))

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.db import Base, SessionLocal, engine  # noqa: E402
from app.fakevec import person_vector  # noqa: E402
from app.main import app  # noqa: E402
from app.matching import index, normalize  # noqa: E402
from app.models import Camera, FaceEmbedding, Person, User  # noqa: E402
from app.security import create_token, hash_password  # noqa: E402


@pytest.fixture
def client():
    """Requests as if from the laptop itself (loopback): the full app, no public-link limits."""
    return TestClient(app, client=("127.0.0.1", 50000))


@pytest.fixture
def db():
    s = SessionLocal()
    yield s
    s.close()


@pytest.fixture
def seeded():
    """Fresh tables with 3 users, 3 cameras, one Blacklist person (face = person_vector(1)) and one VIP (person_vector(2))."""
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with SessionLocal() as s:
        for name, role in (("admin", "admin"), ("executive", "executive"), ("security", "security")):
            s.add(User(username=name, full_name=f"{name} test", role=role, password_hash=hash_password("pw")))
        s.add_all([
            Camera(camera_name="CAM 1", location="gate left", direction="in"),
            Camera(camera_name="CAM 2", location="gate right", direction="in"),
            Camera(camera_name="CAM 3", location="gate out", direction="out"),
        ])
        black = Person(full_name="Blacklist One", category="blacklist", note="")
        black.embeddings.append(FaceEmbedding(vector=json.dumps(normalize(person_vector(1)))))
        vip = Person(full_name="VIP One", category="vip", note="")
        vip.embeddings.append(FaceEmbedding(vector=json.dumps(normalize(person_vector(2)))))
        s.add_all([black, vip])
        s.commit()
    index.dirty = True
    yield


@pytest.fixture
def token():
    """token("security") -> a bearer token for that seeded user."""
    def make(username: str) -> str:
        with SessionLocal() as s:
            return create_token(s.query(User).filter_by(username=username).one())
    return make


@pytest.fixture
def media_dir(tmp_path, monkeypatch):
    """A throwaway media folder, so tests never write to or delete from backend/media."""
    from app import config
    for sub in ("faces", "snapshots"):
        (tmp_path / sub).mkdir()
    monkeypatch.setattr(config, "MEDIA_DIR", tmp_path)
    mount = next(r for r in app.routes if getattr(r, "path", "") == "/media")
    monkeypatch.setattr(mount.app, "all_directories", [tmp_path])
    return tmp_path
