import os
import subprocess

MAX_COMMITS = 20


class RepoError(Exception):
    pass


def _repo_dir(repo):
    repo = os.path.abspath(repo)
    if not os.path.isdir(os.path.join(repo, ".git")):
        raise RepoError(f"not a git repository: {repo}")
    return repo


def _run(cmd, cwd):
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=20)
    if proc.returncode != 0 and not proc.stdout:
        raise RepoError(proc.stderr.strip() or "git failed")
    return proc.stdout


def file_history(repo, path, limit=5):
    """Return [(short_hash, subject), ...] for the commits that touched `path`."""
    repo = _repo_dir(repo)
    limit = min(int(limit), MAX_COMMITS)
    out = subprocess.run(
        ["git", "log", "--format=%h:%s", "-n", str(limit), "--", path],
        cwd=repo, capture_output=True, text=True, timeout=20
    )
    history = []
    for line in out.stdout.splitlines():
        if ":" in line:
            sha, subject = line.split(":", 1)
            history.append((sha, subject))
        elif line.strip():
            history.append(("empty", line.strip()))
    return history


def current_branch(repo):
    repo = _repo_dir(repo)
    return subprocess.run(
        ["git", "rev-parse", "--abbrev-ref", "HEAD"],
        cwd=repo, capture_output=True, text=True, timeout=20
    ).stdout.strip()
