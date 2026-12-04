import shutil
import subprocess
from pathlib import Path

import pytest

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]


def test_javascript_suite_passes() -> None:
    node = shutil.which("node")
    if node is None:
        pytest.fail("Node 20 or later is required to run the JavaScript tests")
    files = sorted(str(path) for path in (REPOSITORY_ROOT / "tests" / "js").glob("*.test.js"))
    assert files, "no JavaScript test found in tests/js"
    result = subprocess.run(
        [node, "--test", *files],
        cwd=REPOSITORY_ROOT,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
