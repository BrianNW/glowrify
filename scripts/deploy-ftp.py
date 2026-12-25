"""Deploy site files to the Glowrify FTP server.

Usage:
    python scripts/deploy-ftp.py --changed          Upload files changed vs git (modified + untracked)
    python scripts/deploy-ftp.py file1 file2 ...    Upload specific repo-relative paths
    python scripts/deploy-ftp.py --all              Upload every site file

Credentials are read from the repo-root .env (FTP_HOST, FTP_PORT, FTP_USER,
FTP_PASS, FTP_REMOTE_DIR). The .env file is gitignored.
"""

import os
import subprocess
import sys
from ftplib import FTP
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

# Files/dirs that exist in the repo but should never be uploaded.
EXCLUDED_NAMES = {".git", ".github", ".env", "node_modules", "booking-app", "__pycache__"}
EXCLUDED_SUFFIXES = {".log"}


def load_env(path):
    env = {}
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        env[key.strip()] = value.strip()
    return env


def is_excluded(rel: Path):
    parts = set(rel.parts)
    if parts & EXCLUDED_NAMES:
        return True
    return rel.suffix in EXCLUDED_SUFFIXES


def changed_files():
    out = subprocess.run(
        ["git", "status", "--porcelain"], cwd=REPO_ROOT, capture_output=True, text=True, check=True
    ).stdout
    files = []
    for line in out.splitlines():
        status = line[:2]
        name = line[3:].strip().strip('"')
        if not name or status.startswith("D"):
            continue
        rel = Path(name)
        if (REPO_ROOT / rel).is_file() and not is_excluded(rel):
            files.append(rel)
    return files


def all_files():
    files = []
    for path in REPO_ROOT.rglob("*"):
        if path.is_file():
            rel = path.relative_to(REPO_ROOT)
            if not is_excluded(rel):
                files.append(rel)
    return files


def ensure_remote_dir(ftp, remote_dir):
    if remote_dir in ("", "/"):
        return
    parts = [p for p in remote_dir.split("/") if p]
    for i in range(len(parts)):
        partial = "/" + "/".join(parts[: i + 1])
        try:
            ftp.mkd(partial)
        except Exception:
            pass  # already exists


def upload(ftp, remote_root, rel: Path):
    local = REPO_ROOT / rel
    remote_dir = remote_root + "/" + "/".join(rel.parent.parts) if rel.parent.parts else remote_root
    ensure_remote_dir(ftp, remote_dir)
    remote_path = remote_dir + "/" + rel.name
    with open(local, "rb") as f:
        ftp.storbinary(f"STOR {remote_path}", f)
    print(f"uploaded {rel.as_posix()} -> {remote_path}")


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        sys.exit(1)

    if args == ["--changed"]:
        files = changed_files()
    elif args == ["--all"]:
        files = all_files()
    else:
        files = [Path(a) for a in args]
        missing = [str(f) for f in files if not (REPO_ROOT / f).is_file()]
        if missing:
            print("Missing local files:", *missing, sep="\n  ")
            sys.exit(1)

    if not files:
        print("Nothing to upload.")
        return

    env = load_env(REPO_ROOT / ".env")
    host = env["FTP_HOST"]
    port = int(env.get("FTP_PORT", "21"))
    user = env["FTP_USER"]
    password = env["FTP_PASS"]
    remote_root = env.get("FTP_REMOTE_DIR", "/").rstrip("/")

    ftp = FTP()
    ftp.connect(host, port, timeout=30)
    ftp.login(user, password)
    try:
        for rel in files:
            upload(ftp, remote_root, rel)
    finally:
        ftp.quit()
    print(f"Done: {len(files)} file(s).")


if __name__ == "__main__":
    main()
