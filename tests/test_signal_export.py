import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from schemas import CHANNELS, Metrics, SignalPreview
from signal_core.__main__ import main
from signal_core.export import build_preview
from signal_core.ingest import FloatArray
from signal_core.session import build_session
from synthetic_signals import (
    DATASET_LABELS,
    dataset_samples,
    recording,
    sinusoid,
    write_edf,
    write_pair,
)

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ("metrics.json", "signal_preview.json")
PREVIEW_ALPHA_UV = {"Fz": 30, "Pz": 45}


def amplitude(trace: list[float], frequency_hz: float) -> float:
    middle = np.asarray(trace[500:2500])
    times = np.arange(middle.size) / 50
    return float(2 * abs(np.mean(middle * np.exp(-2j * np.pi * frequency_hz * times))))


def drifting(samples: int) -> FloatArray:
    return np.stack(
        [
            sinusoid(10, PREVIEW_ALPHA_UV.get(name, 20), samples)
            + sinusoid(0.2, 50, samples)
            + sinusoid(40, 30, samples)
            for name in CHANNELS
        ]
    )


def test_preview_holds_fz_and_pz_at_50_hz() -> None:
    session = build_session(
        "Subject99",
        recording(drifting(35000), "Subject99_1.edf"),
        recording(drifting(31000), "Subject99_2.edf"),
    )

    preview = build_preview(session)

    assert (preview.sampling_rate_hz, preview.duration_s, preview.boundary_s) == (50, 120, 60)
    for name, trace in (("Fz", preview.channels.Fz), ("Pz", preview.channels.Pz)):
        alpha_uv = PREVIEW_ALPHA_UV[name]
        assert (len(trace.raw), len(trace.filtered)) == (6000, 6000)
        assert amplitude(trace.raw, 10) == pytest.approx(alpha_uv, rel=0.05)
        assert amplitude(trace.filtered, 10) == pytest.approx(alpha_uv, rel=0.05)
        assert amplitude(trace.raw, 0.2) == pytest.approx(50, rel=0.05)
        assert amplitude(trace.filtered, 0.2) <= 5


def arguments(rest: Path, task: Path, out: Path) -> list[str]:
    return ["--rest", str(rest), "--task", str(task), "--subject", "Subject99", "--out", str(out)]


def test_invalid_values_write_no_artifacts(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    rest, task = write_pair(tmp_path)
    flat = dataset_samples(70)
    flat[DATASET_LABELS.index("EEG Pz")] = 0
    write_edf(rest, DATASET_LABELS, flat)

    status = main(arguments(rest, task, tmp_path / "out"))

    assert status == 1
    assert "Pz" in capsys.readouterr().err
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize("previous", [b"previous metrics", None])
def test_failed_publication_keeps_the_previous_artifacts(
    tmp_path: Path, previous: bytes | None
) -> None:
    rest, task = write_pair(tmp_path / "input")
    out = tmp_path / "out"
    (out / "signal_preview.json").mkdir(parents=True)
    if previous is not None:
        (out / "metrics.json").write_bytes(previous)

    status = main(arguments(rest, task, out))

    assert status == 1
    left = {path.name: path.read_bytes() for path in out.iterdir() if path.is_file()}
    assert left == ({} if previous is None else {"metrics.json": previous})
    assert [path.name for path in out.iterdir() if path.is_dir()] == ["signal_preview.json"]


def test_committed_samples_match_the_schemas() -> None:
    for subject in ("Subject08", "Subject05", "Subject01"):
        folder = REPOSITORY_ROOT / "data" / "samples" / subject
        metrics = Metrics.model_validate_json((folder / "metrics.json").read_bytes())
        preview = SignalPreview.model_validate_json((folder / "signal_preview.json").read_bytes())

        reports = ["eval_report.coach.json", "eval_report.researcher.json"]
        stories = ["story.coach.json", "story.researcher.json"]
        names = sorted(path.name for path in folder.iterdir())
        assert names == [*reports, "events.json", *ARTIFACTS, *stories]
        assert metrics.session.subject_id == preview.subject_id == subject
        assert [segment.source_file for segment in metrics.session.segments] == [
            f"{subject}_1.edf",
            f"{subject}_2.edf",
        ]


def run_command_line(folder: Path, hash_seed: str) -> list[bytes]:
    rest, task = write_pair(folder / "input")
    environment = os.environ | {
        "PYTHONHASHSEED": hash_seed,
        "PYTHONPATH": str(REPOSITORY_ROOT / "src"),
    }
    subprocess.run(
        [sys.executable, "-m", "signal_core", *arguments(rest, task, folder / "out")],
        env=environment,
        cwd=folder,
        check=True,
    )
    return [(folder / "out" / name).read_bytes() for name in ARTIFACTS]


def test_separate_runs_write_identical_bytes(tmp_path: Path) -> None:
    first = run_command_line(tmp_path / "first", "1")
    second = run_command_line(tmp_path / "second folder", "2")

    assert first == second
    assert all(content.endswith(b"\n") and b"\r" not in content for content in first)
