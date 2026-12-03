import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from git_sandbox import git, isolate_git, new_repository

SETTINGS = Path(__file__).resolve().parents[1] / ".claude" / "settings.json"
BLOCKING_STATUS = 2
LAUNCHER = "run-hook.sh"
VENV_PYTHONS = ["Scripts/python.exe", "bin/python"]


def registered_commands() -> list[str]:
    hooks = json.loads(SETTINGS.read_text(encoding="utf-8"))["hooks"]
    return [
        str(hook["command"])
        for entries in hooks.values()
        for entry in entries
        for hook in entry["hooks"]
    ]


def script_name(command: str) -> str:
    return re.findall(r"[\w-]+\.py", command)[-1]


def posix_shell() -> str:
    if os.name != "nt":
        return "bash"
    git_program = shutil.which("git")
    assert git_program
    exec_path = Path(git(Path(git_program).parent, "--exec-path"))
    return str(exec_path.parents[2] / "bin" / "bash.exe")


def add_fake_venv(checkout: Path, label: str, python_path: str) -> None:
    python = checkout / ".venv" / python_path
    python.parent.mkdir(parents=True)
    python.write_text(
        f'#!/bin/sh\necho "{label} $1"\nexit {BLOCKING_STATUS}\n', encoding="utf-8", newline="\n"
    )
    python.chmod(0o755)


def run_registered(command: str, checkout: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [posix_shell(), "-c", command],
        cwd=checkout,
        env={**os.environ, "CLAUDE_PROJECT_DIR": checkout.as_posix()},
        capture_output=True,
        text=True,
        check=False,
    )


def assert_ran(command: str, checkout: Path, venv_label: str) -> None:
    result = run_registered(command, checkout)

    assert result.returncode == BLOCKING_STATUS, result.stderr
    label, script = result.stdout.strip().split(" ", 1)
    assert label == venv_label
    assert script == f"{checkout.as_posix()}/.claude/hooks/{script_name(command)}"


def install_launcher(checkout: Path) -> None:
    hooks = checkout / ".claude" / "hooks"
    hooks.mkdir(parents=True)
    shutil.copyfile(SETTINGS.parent / "hooks" / LAUNCHER, hooks / LAUNCHER)


@pytest.fixture
def checkouts(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path]:
    isolate_git(monkeypatch)
    main = new_repository(tmp_path / "repo")
    tree = tmp_path / "tree"
    git(main, "worktree", "add", "-q", "-b", "feature/new", str(tree), "main")
    install_launcher(main)
    install_launcher(tree)
    return main, tree


@pytest.mark.parametrize("python_path", VENV_PYTHONS)
@pytest.mark.parametrize("command", registered_commands(), ids=script_name)
def test_hooks_run_in_a_worktree_without_its_own_venv(
    checkouts: tuple[Path, Path], command: str, python_path: str
) -> None:
    main, tree = checkouts
    add_fake_venv(main, "main-venv", python_path)

    assert_ran(command, tree, "main-venv")


@pytest.mark.parametrize("python_path", VENV_PYTHONS)
@pytest.mark.parametrize("command", registered_commands(), ids=script_name)
def test_hooks_prefer_the_venv_of_their_checkout(
    checkouts: tuple[Path, Path], command: str, python_path: str
) -> None:
    main, tree = checkouts
    add_fake_venv(main, "main-venv", python_path)
    add_fake_venv(tree, "tree-venv", python_path)

    assert_ran(command, main, "main-venv")
    assert_ran(command, tree, "tree-venv")


@pytest.mark.parametrize("command", registered_commands(), ids=script_name)
def test_hooks_report_a_missing_venv(checkouts: tuple[Path, Path], command: str) -> None:
    main, _ = checkouts

    result = run_registered(command, main)

    assert result.returncode == 1
    assert "no .venv found" in result.stderr


@pytest.mark.parametrize("command", registered_commands(), ids=script_name)
def test_registered_hooks_exist(command: str) -> None:
    assert (SETTINGS.parent / "hooks" / script_name(command)).is_file()
