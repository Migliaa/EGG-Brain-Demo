import json
import os
import subprocess
import sys
from pathlib import Path

TAIL_LINES = 60


def git_path(directory: Path, option: str) -> Path | None:
    if not directory.is_dir():
        return None
    result = subprocess.run(
        ["git", "rev-parse", "--path-format=absolute", option],
        cwd=directory,
        capture_output=True,
        encoding="utf-8",
        check=False,
    )
    return Path(result.stdout.strip()).resolve() if result.returncode == 0 else None


def active_root(payload_cwd: str | None) -> Path:
    project = Path(os.environ.get("CLAUDE_PROJECT_DIR") or Path.cwd())
    directory = Path(payload_cwd or project)
    repository = git_path(project, "--git-common-dir")
    if repository is None or git_path(directory, "--git-common-dir") != repository:
        return project
    return git_path(directory, "--show-toplevel") or project


def main() -> int:
    try:
        payload = json.load(sys.stdin.buffer)
    except json.JSONDecodeError:
        payload = {}

    if payload.get("stop_hook_active"):
        return 0

    root = active_root(payload.get("cwd"))

    status = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )
    if not status.stdout.strip():
        return 0

    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-x", "-q"],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode == 0:
        return 0

    tail = "\n".join((result.stdout + result.stderr).strip().splitlines()[-TAIL_LINES:])
    print(f"pytest -x -q failed; fix before stopping:\n{tail}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
