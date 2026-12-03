from pathlib import Path
from tempfile import TemporaryDirectory

from event_detector.baseline import (
    MIN_BASELINE_WINDOWS,
    MIN_CLEAN_WINDOWS,
    STD_FLOOR,
    assess_quality,
    fit_baseline,
    score,
)
from event_detector.detect import MIN_CONSECUTIVE_WINDOWS, TRANSITION_WINDOWS, Z_THRESHOLD, detect
from schemas import SEGMENT_S, SESSION_S, Events, Metrics

EVENTS_FILE = "events.json"


def build_events(metrics: Metrics, metrics_sha256: str) -> Events:
    quality = assess_quality(metrics)
    baseline = fit_baseline(metrics)
    scores = score(metrics, baseline)
    return Events.model_validate(
        {
            "schema_version": 1,
            "session": {
                "subject_id": metrics.session.subject_id,
                "duration_s": SESSION_S,
                "boundary_s": SEGMENT_S,
                "window_s": metrics.processing.window_s,
                "step_s": metrics.processing.step_s,
                "metrics_sha256": metrics_sha256,
            },
            "detection": {
                "scale": "ln",
                "z_threshold": Z_THRESHOLD,
                "min_consecutive_windows": MIN_CONSECUTIVE_WINDOWS,
                "transition_windows": TRANSITION_WINDOWS,
                "min_baseline_windows": MIN_BASELINE_WINDOWS,
                "min_clean_windows": MIN_CLEAN_WINDOWS,
                "std_floor": STD_FLOOR,
            },
            "quality": quality,
            "baseline_stats": baseline,
            "windows": scores,
            "events": detect(metrics, baseline, scores, quality),
        }
    )


def write_events(events: Events, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out_dir) as folder:
        staged = Path(folder) / EVENTS_FILE
        staged.write_bytes(f"{events.model_dump_json(indent=2)}\n".encode())
        staged.replace(out_dir / EVENTS_FILE)
