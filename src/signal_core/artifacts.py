import numpy as np

from schemas import CHANNELS
from signal_core.ingest import FloatArray

PEAK_TO_PEAK_THRESHOLD_UV = 150.0


def flag_window(samples_uv: FloatArray) -> list[str]:
    spans = np.ptp(samples_uv, axis=1)
    return [
        name for name, span in zip(CHANNELS, spans, strict=True) if span > PEAK_TO_PEAK_THRESHOLD_UV
    ]
