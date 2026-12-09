"""Make the folder that gets pushed to the Hugging Face Space: committed files only, nothing private.

    python deploy/hf/export_space.py [--out deploy/hf/out/space]

The out folder may be a clone of the Space's git repo: its .git is kept, everything else is replaced.
Commit first: work that is not committed does not go online.
"""
import argparse
import io
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = "deploy/hf"
# Not needed online: the AI model (the Space runs the simulator), project docs, Windows launchers, this folder
LEAVE_OUT = [":(exclude)backend/models", ":(exclude)docs", ":(exclude)deploy", ":(exclude,glob)*.bat"]


def git(*args: str) -> bytes:
    # autocrlf=false: files leave exactly as committed (LF). A CRLF start.sh would not run on Linux.
    return subprocess.run(["git", "-c", "core.autocrlf=false", "-C", str(ROOT), *args],
                          check=True, capture_output=True).stdout


def forbidden(rel: Path) -> str | None:
    """Why this file must never reach a public Space, or None."""
    if rel.suffix in (".db", ".sqlite", ".onnx", ".pt"):
        return "ฐานข้อมูลหรือโมเดล"
    if "media" in rel.parts[:-1]:
        return "ภาพใบหน้าหรือภาพจากกล้อง"
    if rel.name in ("vapid.json", "jwt_secret.txt", "secrets.local.env") or rel.name.startswith(".env"):
        return "กุญแจหรือรหัสลับ"
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / HERE / "out" / "space"))
    out = Path(ap.parse_args().out).resolve()

    out.mkdir(parents=True, exist_ok=True)
    for p in out.iterdir():          # keep the Space clone's .git, replace the rest
        if p.name != ".git":
            shutil.rmtree(p) if p.is_dir() else p.unlink()

    tar = git("archive", "--format=tar", "HEAD", "--", ".", *LEAVE_OUT)
    with tarfile.open(fileobj=io.BytesIO(tar)) as t:
        t.extractall(out, filter="data")
    for src, dst in (("Dockerfile", "Dockerfile"), ("start.sh", "start.sh"), ("SPACE_README.md", "README.md")):
        (out / dst).write_bytes(git("show", f"HEAD:{HERE}/{src}"))

    files = sorted(p for p in out.rglob("*") if p.is_file() and ".git" not in p.relative_to(out).parts)
    problems = [f"{p.relative_to(out).as_posix()}: {why}" for p in files if (why := forbidden(p.relative_to(out)))]
    if b"\r" in (out / "start.sh").read_bytes():
        problems.append("start.sh: มีบรรทัดแบบ Windows (CRLF) จะรันบน Linux ไม่ได้")
    if problems:
        print("หยุด: พบไฟล์ที่ห้ามขึ้นเว็บสาธารณะ", *problems, sep="\n  ", file=sys.stderr)
        return 1

    total = sum(p.stat().st_size for p in files)
    for p in files:
        print(f"{p.stat().st_size:>10,}  {p.relative_to(out).as_posix()}")
    print(f"{len(files)} ไฟล์ รวม {total / 1024 / 1024:.1f} MB -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
