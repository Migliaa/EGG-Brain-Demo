import hashlib
import os
import subprocess
import sys
from pathlib import Path

import pytest

from event_detector.__main__ import main
from schemas import Events
from synthetic_metrics import build_metrics

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
SAMPLES = REPOSITORY_ROOT / "data" / "samples"
SUBJECTS = ("Subject08", "Subject05", "Subject01")


def arguments(metrics: Path, out: Path) -> list[str]:
    return ["--metrics", str(metrics), "--out", str(out)]


@pytest.mark.parametrize("content", [b'{"schema_version": 1}', b"not json", None])
def test_invalid_metrics_write_no_events(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], content: bytes | None
) -> None:
    metrics = tmp_path / "metrics.json"
    if content is not None:
        metrics.write_bytes(content)
    out = tmp_path / "out"
    out.mkdir()
    (out / "events.json").write_bytes(b"previous events")

    status = main(arguments(metrics, out))

    assert status == 1
    assert "event_detector:" in capsys.readouterr().err
    assert [path.name for path in out.iterdir()] == ["events.json"]
    assert (out / "events.json").read_bytes() == b"previous events"


def test_failed_publication_keeps_the_previous_events(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    metrics = tmp_path / "metrics.json"
    metrics.write_bytes(build_metrics().model_dump_json().encode())
    out = tmp_path / "out"
    out.mkdir()
    (out / "events.json").write_bytes(b"previous events")

    def refuse(source: Path, target: Path) -> Path:
        raise PermissionError(f"cannot replace {target.name}")

    monkeypatch.setattr(Path, "replace", refuse)

    status = main(arguments(metrics, out))

    assert status == 1
    assert [path.name for path in out.iterdir()] == ["events.json"]
    assert (out / "events.json").read_bytes() == b"previous events"


def run_command_line(metrics: Path, out: Path, hash_seed: str) -> bytes:
    environment = os.environ | {
        "PYTHONHASHSEED": hash_seed,
        "PYTHONPATH": str(REPOSITORY_ROOT / "src"),
    }
    subprocess.run(
        [sys.executable, "-m", "event_detector", *arguments(metrics, out)],
        env=environment,
        cwd=out.parent,
        check=True,
    )
    return (out / "events.json").read_bytes()


@pytest.mark.parametrize("subject", SUBJECTS)
def test_committed_events_are_reproduced_from_committed_metrics(
    tmp_path: Path, subject: str
) -> None:
    metrics = SAMPLES / subject / "metrics.json"

    first = run_command_line(metrics, tmp_path / "first", "1")
    second = run_command_line(metrics, tmp_path / "second folder", "2")

    assert first == second == (SAMPLES / subject / "events.json").read_bytes()


def committed(subject: str) -> Events:
    events = Events.model_validate_json((SAMPLES / subject / "events.json").read_bytes())
    metrics = (SAMPLES / subject / "metrics.json").read_bytes()
    assert events.session.subject_id == subject
    assert events.session.metrics_sha256 == hashlib.sha256(metrics).hexdigest()
    return events


def test_demo_sessions_show_their_declared_behaviour() -> None:
    clear, flat, noisy = (committed(subject) for subject in SUBJECTS)

    assert clear.quality.status == "ok"
    assert [(event.type, event.metric, event.start_s, event.end_s) for event in clear.events] == [
        ("state_transition", "workload", 45, 75),
        ("workload_peak", "workload", 60, 120),
    ]
    assert (flat.quality.status, flat.events) == ("ok", [])
    assert noisy.quality.status == "low_quality"
    assert noisy.events
    assert {event.confidence for event in noisy.events} == {"low"}
