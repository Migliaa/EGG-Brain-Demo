import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from git_sandbox import HOOKS, git, isolate_git, new_repository

BLOCKING_STATUS = 2


@pytest.fixture
def repository(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    isolate_git(monkeypatch)
    root = new_repository(tmp_path / "repo")
    git(root, "switch", "-q", "-c", "feature/work")
    (root / "test_sample.py").write_text(
        "def test_ok() -> None:\n    assert True\n", encoding="utf-8"
    )
    git(root, "add", ".")
    git(root, "commit", "-q", "-m", "add test")
    return root


def stop(root: Path, payload: str = "{}") -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(HOOKS / "stop_tests.py")],
        input=payload,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=False,
        env={**os.environ, "CLAUDE_PROJECT_DIR": str(root)},
    )


def break_test(root: Path) -> None:
    (root / "test_sample.py").write_text(
        "def test_ok() -> None:\n    assert False\n", encoding="utf-8"
    )


def test_stop_is_allowed_with_a_clean_tree(repository: Path) -> None:
    assert stop(repository).returncode == 0


def test_stop_is_blocked_by_a_failing_test_in_a_dirty_tree(repository: Path) -> None:
    break_test(repository)

    result = stop(repository)

    assert result.returncode == BLOCKING_STATUS
    assert "fix before stopping" in result.stderr


def test_stop_is_allowed_when_tests_pass_in_a_dirty_tree(repository: Path) -> None:
    (repository / "extra.txt").write_text("x\n", encoding="utf-8")

    assert stop(repository).returncode == 0


def test_stop_does_not_loop_when_the_hook_is_already_active(repository: Path) -> None:
    break_test(repository)

    assert stop(repository, '{"stop_hook_active": true}').returncode == 0


@pytest.fixture
def worktree(repository: Path) -> Path:
    linked = repository.parent / "linked"
    git(repository, "worktree", "add", "-q", "-b", "feature/parallel", str(linked), "main")
    git(linked, "merge", "-q", "--ff-only", "feature/work")
    return linked


def stop_in(project: Path, cwd: Path) -> subprocess.CompletedProcess[str]:
    return stop(project, json.dumps({"cwd": str(cwd)}))


def test_stop_checks_the_worktree_named_by_the_payload(repository: Path, worktree: Path) -> None:
    break_test(worktree)

    assert stop_in(repository, worktree).returncode == BLOCKING_STATUS


def test_stop_ignores_the_project_directory_when_the_worktree_is_green(
    repository: Path, worktree: Path
) -> None:
    break_test(repository)
    (worktree / "extra.txt").write_text("x\n", encoding="utf-8")

    assert stop_in(repository, worktree).returncode == 0


def test_stop_runs_the_whole_checkout_from_a_subdirectory(repository: Path) -> None:
    break_test(repository)
    nested = repository / "docs"
    nested.mkdir()

    assert stop_in(repository, nested).returncode == BLOCKING_STATUS


def test_stop_falls_back_to_the_project_outside_a_repository(repository: Path) -> None:
    break_test(repository)

    assert stop_in(repository, repository.parent).returncode == BLOCKING_STATUS


def test_stop_falls_back_to_the_project_when_the_directory_is_gone(repository: Path) -> None:
    break_test(repository)

    assert stop_in(repository, repository / "removed").returncode == BLOCKING_STATUS


def test_stop_never_runs_the_tests_of_another_repository(repository: Path) -> None:
    other = new_repository(repository.parent / "other")
    (other / "test_other.py").write_text(
        "def test_other() -> None:\n    assert True\n", encoding="utf-8"
    )
    break_test(repository)

    assert stop_in(repository, other).returncode == BLOCKING_STATUS


@pytest.mark.parametrize("name", ["attività", "čaj"])
def test_stop_checks_a_worktree_with_a_non_ascii_path(repository: Path, name: str) -> None:
    linked = repository.parent / name
    git(repository, "worktree", "add", "-q", "-b", "feature/accent", str(linked), "HEAD")
    break_test(linked)
    payload = json.dumps({"cwd": str(linked)}, ensure_ascii=False)

    assert stop(repository, payload).returncode == BLOCKING_STATUS
