import math
from collections.abc import Collection, Mapping

from schemas import CHANNELS, REGIONS, WINDOW_COUNT, Metrics

REST_PATTERN = (1, -1, 1, -1, 1, -1, 1, -1, 1, -1, 0)
SPREAD = 0.1
POWER = 10.0

Values = Mapping[int, float]
RegionPowers = Mapping[tuple[str, str], Values]


def at_z(z: float) -> float:
    return math.exp(SPREAD * z)


def series(overrides: Values) -> list[float]:
    default = [at_z(step) for step in REST_PATTERN] + [1.0] * (WINDOW_COUNT - len(REST_PATTERN))
    return [overrides.get(index, value) for index, value in enumerate(default)]


def _condition(start_s: int) -> str:
    if start_s + 10 <= 60:
        return "rest"
    return "task" if start_s >= 60 else "transition"


def _window(
    index: int, workload: float, engagement: float, flagged: bool, powers: RegionPowers
) -> dict[str, object]:
    bands = {"theta": POWER, "alpha": POWER, "beta": POWER}
    return {
        "index": index,
        "start_s": index * 5,
        "end_s": index * 5 + 10,
        "condition": _condition(index * 5),
        "channels": {name: bands for name in CHANNELS},
        "regions": {
            region: {band: powers.get((region, band), {}).get(index, POWER) for band in bands}
            for region in REGIONS
        },
        "workload": workload,
        "engagement": engagement,
        "artifact_flag": flagged,
        "artifact_channels": ["Fz"] if flagged else [],
    }


def build_metrics(
    workload: Values | None = None,
    engagement: Values | None = None,
    flagged: Collection[int] = (),
    powers: RegionPowers | None = None,
) -> Metrics:
    workloads = series(workload or {})
    engagements = series(engagement or {})
    segments = [
        {
            "condition": condition,
            "start_s": start,
            "end_s": start + 60,
            "source_start_s": 0,
            "source_end_s": 60,
            "source_file": f"Subject99_{number}.edf",
            "source_sha256": "0" * 64,
        }
        for number, condition, start in ((1, "rest", 0), (2, "task", 60))
    ]
    return Metrics.model_validate(
        {
            "schema_version": 1,
            "session": {"subject_id": "Subject99", "sampling_rate_hz": 500, "segments": segments},
            "processing": {
                "filter_design": "zero-phase FIR",
                "bandpass_hz": (1, 40),
                "notch_hz": 50,
                "window_s": 10,
                "step_s": 5,
                "welch_window": "hamming",
                "welch_segment_s": 2,
                "welch_overlap": 0.5,
                "bands_hz": {"theta": (4, 8), "alpha": (8, 13), "beta": (13, 30)},
                "artifact_threshold_uv": 150,
            },
            "windows": [
                _window(index, workloads[index], engagements[index], index in flagged, powers or {})
                for index in range(WINDOW_COUNT)
            ],
        }
    )
