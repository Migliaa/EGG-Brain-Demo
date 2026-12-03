from pathlib import Path

import numpy as np
import pytest

from schemas import CHANNELS
from signal_core.filtering import filter_recording
from signal_core.ingest import RecordingError, load_recording
from signal_core.session import build_session
from synthetic_signals import (
    DATASET_LABELS,
    dataset_samples,
    on_every_channel,
    recording,
    sinusoid,
    write_edf,
)


def test_loader_normalizes_channel_names_into_canonical_order(tmp_path: Path) -> None:
    labels = [f"eeg {name.upper()}" for name in reversed(CHANNELS)]
    labels += ["EEG A2-A1", "ECG ECG"]
    levels = [float(CHANNELS.index(name) + 1) for name in reversed(CHANNELS)] + [500.0, 600.0]
    samples = np.outer(levels, np.ones(1000))

    loaded = load_recording(write_edf(tmp_path / "shuffled.edf", labels, samples))

    assert loaded.samples_uv.shape == (19, 1000)
    np.testing.assert_allclose(loaded.samples_uv[:, 0], np.arange(1, 20), atol=0.05)


def test_session_joins_last_minute_of_rest_with_first_minute_of_task() -> None:
    rest = on_every_channel(sinusoid(0.5, 100, 35007)) + np.arange(19)[:, None]
    task = on_every_channel(sinusoid(0.7, 80, 31000)) - np.arange(19)[:, None]
    rest_recording = recording(rest, "Subject99_1.edf")
    task_recording = recording(task, "Subject99_2.edf")

    session = build_session("Subject99", rest_recording, task_recording)

    np.testing.assert_array_equal(session.raw_uv[:, :30000], rest[:, -30000:])
    np.testing.assert_array_equal(session.raw_uv[:, 30000:], task[:, :30000])
    np.testing.assert_array_equal(
        session.filtered_uv,
        np.hstack(
            [
                filter_recording(rest_recording).samples_uv[:, -30000:],
                filter_recording(task_recording).samples_uv[:, :30000],
            ]
        ),
    )
    np.testing.assert_allclose(
        session.raw_preview_uv[:, 100:2900], rest[:, -30000::10][:, 100:2900], atol=0.5
    )
    np.testing.assert_allclose(
        session.raw_preview_uv[:, 3100:5900], task[:, :30000:10][:, 100:2900], atol=0.5
    )
    assert [
        (segment.condition, segment.source_file, segment.source_start_s, segment.source_end_s)
        for segment in session.segments
    ] == [("rest", "Subject99_1.edf", 10.014, 70.014), ("task", "Subject99_2.edf", 0.0, 60.0)]


def test_loader_rejects_unusable_recordings(tmp_path: Path) -> None:
    samples = dataset_samples(60)
    without_pz = [label for label in DATASET_LABELS if label != "EEG Pz"]
    with pytest.raises(RecordingError, match="missing channels: Pz"):
        load_recording(write_edf(tmp_path / "missing.edf", without_pz, samples[: len(without_pz)]))

    doubled = [*DATASET_LABELS[:-1], "pz"]
    with pytest.raises(RecordingError, match="more than one signal maps to channel Pz"):
        load_recording(write_edf(tmp_path / "doubled.edf", doubled, samples))

    slow = write_edf(tmp_path / "slow.edf", DATASET_LABELS, dataset_samples(60, 250), 250)
    with pytest.raises(RecordingError, match="250 Hz"):
        load_recording(slow)

    full = load_recording(write_edf(tmp_path / "full.edf", DATASET_LABELS, samples))
    short = load_recording(write_edf(tmp_path / "short.edf", DATASET_LABELS, dataset_samples(59)))
    with pytest.raises(RecordingError, match=r"rest recording short\.edf lasts 59 s"):
        build_session("Subject99", short, full)
    with pytest.raises(RecordingError, match=r"task recording short\.edf lasts 59 s"):
        build_session("Subject99", full, short)


def test_filter_keeps_alpha_and_removes_drift_and_line_noise() -> None:
    samples = np.stack([sinusoid(frequency, 100, 30000) for frequency in (10, 0.2, 50)])

    filtered = filter_recording(recording(samples)).samples_uv

    alpha, drift, line = np.abs(filtered[:, 5000:-5000]).max(axis=1)
    assert alpha == pytest.approx(100, rel=0.05)
    assert drift <= 10
    assert line <= 10
