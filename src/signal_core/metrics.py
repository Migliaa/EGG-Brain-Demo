import numpy as np
from mne.time_frequency import psd_array_welch

from schemas import CHANNELS, REGIONS, SEGMENT_S, SESSION_S, SOURCE_RATE_HZ, Metrics
from signal_core.artifacts import PEAK_TO_PEAK_THRESHOLD_UV, flag_window
from signal_core.filtering import BANDPASS_HZ, NOTCH_HZ
from signal_core.ingest import FloatArray
from signal_core.session import Session

WINDOW_S = 10
STEP_S = 5
WELCH_SEGMENT_S = 2
WELCH_OVERLAP = 0.5
BANDS_HZ = {"theta": (4.0, 8.0), "alpha": (8.0, 13.0), "beta": (13.0, 30.0)}
REGION_ROWS = {
    region: [CHANNELS.index(name) for name in names] for region, names in REGIONS.items()
}
ALL_REGION_ROWS = [row for rows in REGION_ROWS.values() for row in rows]


def _band_powers(samples_uv: FloatArray) -> dict[str, FloatArray]:
    segment = WELCH_SEGMENT_S * SOURCE_RATE_HZ
    density, frequencies = psd_array_welch(
        samples_uv,
        SOURCE_RATE_HZ,
        n_fft=segment,
        n_per_seg=segment,
        n_overlap=round(segment * WELCH_OVERLAP),
        window="hamming",
        average="mean",
        verbose="ERROR",
    )
    bin_width = 1 / WELCH_SEGMENT_S
    return {
        band: density[:, (frequencies >= low) & (frequencies < high)].sum(axis=1) * bin_width
        for band, (low, high) in BANDS_HZ.items()
    }


def _condition(start_s: int) -> str:
    if start_s + WINDOW_S <= SEGMENT_S:
        return "rest"
    if start_s >= SEGMENT_S:
        return "task"
    return "transition"


def _window(index: int, filtered_uv: FloatArray) -> dict[str, object]:
    start_s = index * STEP_S
    samples = filtered_uv[:, start_s * SOURCE_RATE_HZ : (start_s + WINDOW_S) * SOURCE_RATE_HZ]
    powers = _band_powers(samples)
    regions = {
        region: {band: values[rows].mean() for band, values in powers.items()}
        for region, rows in REGION_ROWS.items()
    }
    across = {band: values[ALL_REGION_ROWS].mean() for band, values in powers.items()}
    with np.errstate(divide="ignore", invalid="ignore"):
        workload = regions["frontal"]["theta"] / regions["parietal"]["alpha"]
        engagement = across["beta"] / (across["alpha"] + across["theta"])
    artifact_channels = flag_window(samples)
    return {
        "index": index,
        "start_s": start_s,
        "end_s": start_s + WINDOW_S,
        "condition": _condition(start_s),
        "channels": {
            name: {band: values[row] for band, values in powers.items()}
            for row, name in enumerate(CHANNELS)
        },
        "regions": regions,
        "workload": workload,
        "engagement": engagement,
        "artifact_flag": bool(artifact_channels),
        "artifact_channels": artifact_channels,
    }


def compute_metrics(session: Session) -> Metrics:
    window_count = (SESSION_S - WINDOW_S) // STEP_S + 1
    return Metrics.model_validate(
        {
            "schema_version": 1,
            "session": {
                "subject_id": session.subject_id,
                "sampling_rate_hz": SOURCE_RATE_HZ,
                "segments": session.segments,
            },
            "processing": {
                "filter_design": "zero-phase FIR",
                "bandpass_hz": BANDPASS_HZ,
                "notch_hz": NOTCH_HZ,
                "window_s": WINDOW_S,
                "step_s": STEP_S,
                "welch_window": "hamming",
                "welch_segment_s": WELCH_SEGMENT_S,
                "welch_overlap": WELCH_OVERLAP,
                "bands_hz": BANDS_HZ,
                "artifact_threshold_uv": PEAK_TO_PEAK_THRESHOLD_UV,
            },
            "windows": [_window(index, session.filtered_uv) for index in range(window_count)],
        }
    )
