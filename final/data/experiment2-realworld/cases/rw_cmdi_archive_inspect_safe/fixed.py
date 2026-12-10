import logging
import os
import shlex
import subprocess

log = logging.getLogger("upload-scan")
TAR = os.environ.get("TAR_BIN", "tar")
MAX_MEMBERS = 1000
SUSPICIOUS = (".exe", ".dll", ".bat", ".ps1", ".sh")


def build_command(archive_path):
    return [TAR, "-tzf", archive_path]


def list_members(upload_dir, filename):
    """List the files inside an uploaded .tar.gz without extracting it."""
    path = os.path.join(upload_dir, os.path.basename(filename))
    if not os.path.isfile(path):
        raise FileNotFoundError(filename)
    cmd = build_command(path)
    log.info("running: %s", shlex.join(cmd))
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30, shell=False)
    if proc.returncode != 0:
        raise ValueError(f"not a valid archive: {filename}")
    members = [line.strip() for line in proc.stdout.splitlines() if line.strip()]
    return members[:MAX_MEMBERS]


def scan_upload(upload_dir, filename):
    members = list_members(upload_dir, filename)
    flagged = [m for m in members if m.lower().endswith(SUSPICIOUS) or m.startswith(("/", "..")) or "/../" in m]
    return {"file": os.path.basename(filename), "members": len(members), "flagged": flagged}
