"""The Render image runs as user 1000, and start.sh seeds a fresh SQLite database into backend/ on every start.

`COPY backend/requirements.txt backend/requirements.txt` creates backend/ as root, and a later `COPY --chown=1000`
into that existing folder re-owns only what it copies, not the folder itself. Then seed.py cannot create
backend/media or smartpole.db, start.sh stops, and Render reports "Failed deploy".
"""
import re
from pathlib import Path

DOCKERFILE = Path(__file__).resolve().parents[2] / "deploy" / "render" / "Dockerfile"


def instructions() -> list[str]:
    lines = DOCKERFILE.read_text(encoding="utf-8").splitlines()
    return [ln.strip() for ln in lines if ln.strip() and not ln.lstrip().startswith("#")]


def test_backend_folder_is_owned_by_the_runtime_user_before_user_switch():
    steps = instructions()
    user_at = next(i for i, s in enumerate(steps) if s.startswith("USER 1000"))
    before = steps[:user_at]
    assert any(re.match(r"RUN\b.*\bchown\b.*\b1000\b.*\bbackend\b", s) for s in before), (
        "backend/ must be chowned to 1000 by a RUN step before USER 1000"
    )


def test_server_runs_as_user_1000_not_root():
    assert "USER 1000" in instructions()
