import os
import subprocess
import sys
from pathlib import Path

import pytest

from git_sandbox import HOOKS, git, isolate_git, new_repository

BLOCKING_STATUS = 2
CONSTITUTION = ("mission.md", "tech-stack.md", "roadmap.md")
FEATURE_FILES = ("plan.md", "requirements.md", "validation.md")


@pytest.fixture
def repository(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    isolate_git(monkeypatch)
    root = new_repository(tmp_path / "repo")
    git(root, "switch", "-q", "-c", "feature/work")
    (root / "src").mkdir()
    return root


def write_constitution(root: Path) -> None:
    (root / "specs").mkdir(exist_ok=True)
    for name in CONSTITUTION:
        (root / "specs" / name).write_text("x\n", encoding="utf-8")


def write_feature(
    root: Path, name: str = "m1-first", files: tuple[str, ...] = FEATURE_FILES
) -> None:
    folder = root / "specs" / "features" / name
    folder.mkdir(parents=True)
    for file in files:
        (folder / file).write_text("x\n", encoding="utf-8")


def edit(root: Path, relative_path: str) -> subprocess.CompletedProcess[str]:
    payload = f'{{"tool_input": {{"file_path": "{(root / relative_path).as_posix()}"}}}}'
    return subprocess.run(
        [sys.executable, str(HOOKS / "enforce-sdd.py")],
        input=payload,
        capture_output=True,
        text=True,
        check=False,
        env={**os.environ, "CLAUDE_PROJECT_DIR": str(root)},
    )


def test_src_edit_is_allowed_with_constitution_and_a_complete_spec(repository: Path) -> None:
    write_constitution(repository)
    write_feature(repository)

    assert edit(repository, "src/app/module.py").returncode == 0


def test_src_edit_is_blocked_on_main(repository: Path) -> None:
    write_constitution(repository)
    write_feature(repository)
    git(repository, "switch", "-q", "main")

    result = edit(repository, "src/app/module.py")

    assert result.returncode == BLOCKING_STATUS
    assert "'main'" in result.stderr


def test_src_edit_is_blocked_without_constitution(repository: Path) -> None:
    write_feature(repository)

    result = edit(repository, "src/app/module.py")

    assert result.returncode == BLOCKING_STATUS
    assert "Missing constitution files" in result.stderr


@pytest.mark.parametrize("missing", FEATURE_FILES)
def test_src_edit_is_blocked_with_an_incomplete_spec(repository: Path, missing: str) -> None:
    write_constitution(repository)
    write_feature(repository, files=tuple(name for name in FEATURE_FILES if name != missing))

    result = edit(repository, "src/app/module.py")

    assert result.returncode == BLOCKING_STATUS
    assert "No complete feature spec" in result.stderr


def test_templates_do_not_count_as_a_feature_spec(repository: Path) -> None:
    write_constitution(repository)
    templates = repository / "specs" / "templates"
    templates.mkdir()
    for name in FEATURE_FILES:
        (templates / name).write_text("x\n", encoding="utf-8")

    assert edit(repository, "src/app/module.py").returncode == BLOCKING_STATUS


def test_edits_outside_src_are_never_blocked(repository: Path) -> None:
    git(repository, "switch", "-q", "main")

    assert edit(repository, "README.md").returncode == 0
    assert edit(repository, "tests/test_a.py").returncode == 0


def test_payload_without_a_path_blocks_nothing(repository: Path) -> None:
    result = subprocess.run(
        [sys.executable, str(HOOKS / "enforce-sdd.py")],
        input="{}",
        capture_output=True,
        text=True,
        check=False,
        env={**os.environ, "CLAUDE_PROJECT_DIR": str(repository)},
    )

    assert result.returncode == 0
