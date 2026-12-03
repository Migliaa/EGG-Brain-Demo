from dataclasses import dataclass
from typing import Literal

import numpy as np
from mne.filter import resample

from schemas import PREVIEW_RATE_HZ, SEGMENT_S, SOURCE_RATE_HZ, Segment
from signal_core.filtering import filter_recording
from signal_core.ingest import FloatArray, Recording, RecordingError

SEGMENT_SAMPLES = SEGMENT_S * SOURCE_RATE_HZ
PREVIEW_SEGMENT_SAMPLES = SEGMENT_S * PREVIEW_RATE_HZ
DECIMATION = SOURCE_RATE_HZ // PREVIEW_RATE_HZ


@dataclass(frozen=True)
class Session:
    subject_id: str
    segments: tuple[Segment, Segment]
    raw_uv: FloatArray
    filtered_uv: FloatArray
    raw_preview_uv: FloatArray
    filtered_preview_uv: FloatArray


def _require_full_segment(condition: str, recording: Recording) -> None:
    samples = recording.samples_uv.shape[1]
    if samples < SEGMENT_SAMPLES:
        seconds = samples / SOURCE_RATE_HZ
        raise RecordingError(
            f"{condition} recording {recording.file_name} lasts {seconds:g} s, "
            f"at least {SEGMENT_S} s are needed"
        )


def _require_subject_file(condition: str, recording: Recording, expected: str) -> None:
    if recording.file_name != expected:
        raise RecordingError(
            f"{condition} recording of {expected.rsplit('_', 1)[0]} must be named {expected}, "
            f"got {recording.file_name}"
        )


def _join(rest: FloatArray, task: FloatArray) -> FloatArray:
    return np.hstack([rest[:, -SEGMENT_SAMPLES:], task[:, :SEGMENT_SAMPLES]])


def _join_preview(rest: FloatArray, task: FloatArray) -> FloatArray:
    on_preview_grid = rest[:, rest.shape[1] % DECIMATION :]
    slow_rest, slow_task = (
        resample(samples, down=DECIMATION, method="polyphase", verbose="ERROR")
        for samples in (on_preview_grid, task)
    )
    return np.hstack(
        [slow_rest[:, -PREVIEW_SEGMENT_SAMPLES:], slow_task[:, :PREVIEW_SEGMENT_SAMPLES]]
    )


def _segment(
    condition: Literal["rest", "task"], recording: Recording, start_s: int, first_sample: int
) -> Segment:
    source_start_s = first_sample / SOURCE_RATE_HZ
    return Segment(
        condition=condition,
        start_s=start_s,
        end_s=start_s + SEGMENT_S,
        source_start_s=source_start_s,
        source_end_s=source_start_s + SEGMENT_S,
        source_file=recording.file_name,
        source_sha256=recording.sha256,
    )


def build_session(subject_id: str, rest: Recording, task: Recording) -> Session:
    _require_subject_file("rest", rest, f"{subject_id}_1.edf")
    _require_subject_file("task", task, f"{subject_id}_2.edf")
    _require_full_segment("rest", rest)
    _require_full_segment("task", task)
    filtered_rest = filter_recording(rest).samples_uv
    filtered_task = filter_recording(task).samples_uv
    return Session(
        subject_id=subject_id,
        segments=(
            _segment("rest", rest, 0, rest.samples_uv.shape[1] - SEGMENT_SAMPLES),
            _segment("task", task, SEGMENT_S, 0),
        ),
        raw_uv=_join(rest.samples_uv, task.samples_uv),
        filtered_uv=_join(filtered_rest, filtered_task),
        raw_preview_uv=_join_preview(rest.samples_uv, task.samples_uv),
        filtered_preview_uv=_join_preview(filtered_rest, filtered_task),
    )
