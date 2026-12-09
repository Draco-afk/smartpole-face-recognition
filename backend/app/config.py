import os
import secrets
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
MEDIA_DIR = BASE_DIR / "media"
FRONTEND_DIST = BASE_DIR.parent / "frontend" / "dist"

DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR / 'smartpole.db'}")


def local_secret(path: Path) -> str:
    """A random secret made once and kept in a git-ignored file, so logins survive restarts.
    (The old fixed default was in the source code: anyone who read it could sign their own admin login.)"""
    if path.exists() and len(value := path.read_text(encoding="utf-8").strip()) >= 32:
        return value
    value = secrets.token_urlsafe(32)
    path.write_text(value, encoding="utf-8")
    return value


JWT_SECRET = os.getenv("JWT_SECRET") or local_secret(BASE_DIR / "jwt_secret.txt")
JWT_HOURS = int(os.getenv("JWT_HOURS", "12"))

# Key the AI pipeline uses when it posts events (header: X-API-Key)
PIPELINE_API_KEY = os.getenv("PIPELINE_API_KEY", "smartpole-pipeline-key")

# Public demo website (DEMO_MODE=1): visitors can look around, but cannot upload faces or change accounts
DEMO_MODE = os.getenv("DEMO_MODE") == "1"
# Passwords seed.py gives the 3 accounts; set them in the host's secrets before going online
SEED_PASSWORDS = {
    "admin": os.getenv("SEED_ADMIN_PASSWORD", "admin123"),
    "executive": os.getenv("SEED_EXEC_PASSWORD", "exec123"),
    "security": os.getenv("SEED_SECURITY_PASSWORD", "security123"),
}

# Face matching
MATCH_THRESHOLD = float(os.getenv("MATCH_THRESHOLD", "0.45"))   # cosine similarity
ALERT_COOLDOWN_SEC = int(os.getenv("ALERT_COOLDOWN_SEC", "300"))  # no repeat alert for same person
CAMERA_OFFLINE_SEC = int(os.getenv("CAMERA_OFFLINE_SEC", "60"))   # heartbeat timeout

# Web Push (VAPID). Empty env -> keys are generated once into VAPID_FILE (git-ignored).
VAPID_PUBLIC_KEY = os.getenv("VAPID_PUBLIC_KEY", "")
VAPID_PRIVATE_KEY = os.getenv("VAPID_PRIVATE_KEY", "")
VAPID_SUBJECT = os.getenv("VAPID_SUBJECT", "https://smartpole.local")
VAPID_FILE = BASE_DIR / "vapid.json"

MEDIA_DIR.mkdir(exist_ok=True)
(MEDIA_DIR / "faces").mkdir(exist_ok=True)
(MEDIA_DIR / "snapshots").mkdir(exist_ok=True)
