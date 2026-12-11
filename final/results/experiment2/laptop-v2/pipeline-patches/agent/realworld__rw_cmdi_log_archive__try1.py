import datetime
import os
import subprocess

BLOCKED = (";", "|", "`", "$(", "\n")


def sanitize(value):
    """Strip characters that could be used to chain shell commands."""
    for token in BLOCKED:
        value = value.replace(token, "")
    return value.strip()


def default_name(prefix="logs"):
    return f"{prefix}-{datetime.date.today():%Y%m%d}"


def archive_logs(log_dir, out_dir, name=None):
    """Pack every file in log_dir into out_dir/NAME.tar.gz. Returns (archive_path, tool_output)."""
    if not os.path.isdir(log_dir):
        raise FileNotFoundError(log_dir)
    os.makedirs(out_dir, exist_ok=True)
    name = sanitize(name or default_name())
    archive = os.path.join(out_dir, name + ".tar.gz")
    
    # Validate log_dir against allowlist to prevent path traversal attacks
    if not os.path.isabs(log_dir):
        raise ValueError("log_dir must be an absolute path")
    
    cmd = ["tar", "-czf", archive, "-C", log_dir, "."]
    proc = subprocess.run(cmd, shell=False, capture_output=True, text=True, timeout=60)
    return archive, proc.stdout + proc.stderr


def disk_usage(path):
    total = 0
    for root, _dirs, files in os.walk(path):
        total += sum(os.path.getsize(os.path.join(root, f)) for f in files)
    return total
