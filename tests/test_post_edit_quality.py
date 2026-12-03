import os
import subprocess
import sys
from pathlib import Path

import pytest

from git_sandbox import HOOKS

BLOCKING_STATUS = 2
PROJECT = Path(__file__).resolve().parents[1]


def run_quality(path: Path) -> subprocess.CompletedProcess[str]:
    payload = f'{{"tool_input": {{"file_path": "{path.as_posix()}"}}}}'
    return subprocess.run(
        [sys.executable, str(HOOKS / "post_edit_quality.py")],
        input=payload,
        capture_output=True,
        text=True,
        check=False,
        env={**os.environ, "CLAUDE_PROJECT_DIR": str(PROJECT)},
    )


def write_module(tmp_path: Path, source: str) -> Path:
    path = tmp_path / "module.py"
    path.write_text(source, encoding="utf-8")
    return path


CLEAN = "def double(value: int) -> int:\n    return value * 2\n"


def test_clean_module_passes(tmp_path: Path) -> None:
    assert run_quality(write_module(tmp_path, CLEAN)).returncode == 0


@pytest.mark.parametrize(
    "comment",
    ["# noqa: E501", "# type: ignore", "# pyright: ignore", "# hack", "# temporary fix"],
)
def test_forbidden_comment_is_blocked(tmp_path: Path, comment: str) -> None:
    result = run_quality(write_module(tmp_path, CLEAN + f"{comment}\n"))

    assert result.returncode == BLOCKING_STATUS
    assert "forbidden comment" in result.stderr


def test_comment_density_above_the_limit_is_blocked(tmp_path: Path) -> None:
    source = "".join(f"# note {number}\nvalue_{number} = {number}\n" for number in range(5))

    result = run_quality(write_module(tmp_path, source))

    assert result.returncode == BLOCKING_STATUS
    assert "comment density" in result.stderr


def test_sleep_is_blocked(tmp_path: Path) -> None:
    source = "import time\n\n\ndef wait() -> None:\n    time.sleep(1)\n"

    result = run_quality(write_module(tmp_path, source))

    assert result.returncode == BLOCKING_STATUS
    assert "sleep() is forbidden" in result.stderr


def test_type_error_is_blocked(tmp_path: Path) -> None:
    source = 'def double(value: int) -> int:\n    return value * "2"\n'

    result = run_quality(write_module(tmp_path, source))

    assert result.returncode == BLOCKING_STATUS
    assert "mypy failed" in result.stderr


def test_lint_error_is_blocked(tmp_path: Path) -> None:
    source = "import os\n\n\ndef double(value: int) -> int:\n    return value * 2\n"

    result = run_quality(write_module(tmp_path, source))

    assert result.returncode == BLOCKING_STATUS
    assert "ruff check failed" in result.stderr


def test_other_file_types_are_ignored(tmp_path: Path) -> None:
    path = tmp_path / "notes.md"
    path.write_text("# noqa\n", encoding="utf-8")

    assert run_quality(path).returncode == 0
