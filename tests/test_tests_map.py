import subprocess
import sys
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPOSITORY_ROOT / "scripts" / "check_tests_map.py"


def check_map(directory: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *arguments],
        cwd=directory,
        capture_output=True,
        text=True,
        check=False,
    )


def test_map_names_every_test() -> None:
    result = check_map(REPOSITORY_ROOT)
    assert result.returncode == 0, result.stdout + result.stderr


def test_map_check_reads_first_capture_group(tmp_path: Path) -> None:
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_sample.py").write_text("def test_a():\n", encoding="utf-8")
    (tmp_path / "TESTS.md").write_text("- `test_a`\n", encoding="utf-8")
    result = check_map(tmp_path, "--pattern", r"^def (test_\w+)(\()")
    assert result.returncode == 0, result.stdout + result.stderr


def test_map_check_reads_javascript_tests(tmp_path: Path) -> None:
    (tmp_path / "tests" / "js").mkdir(parents=True)
    source = 'test("test_painted", () => {});'
    (tmp_path / "tests" / "js" / "view.test.js").write_text(source, encoding="utf-8")
    (tmp_path / "TESTS.md").write_text("", encoding="utf-8")
    result = check_map(tmp_path)
    assert result.returncode == 1
    assert "not in TESTS.md: test_painted" in result.stdout
