import hashlib
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import numpy.typing as npt
from mne.io import read_raw_edf

from schemas import CHANNELS, SOURCE_RATE_HZ

FloatArray = npt.NDArray[np.float64]

MICROVOLTS_PER_VOLT = 1e6
CHANNEL_BY_FOLDED_NAME = {name.casefold(): name for name in CHANNELS}


class RecordingError(ValueError):
    pass


@dataclass(frozen=True)
class Recording:
    samples_uv: FloatArray
    sampling_rate_hz: float
    file_name: str
    sha256: str


def _channel_rows(labels: Sequence[str], file_name: str) -> list[int]:
    rows: dict[str, int] = {}
    for row, label in enumerate(labels):
        folded = label.strip().casefold().removeprefix("eeg ").strip()
        name = CHANNEL_BY_FOLDED_NAME.get(folded)
        if name is None:
            continue
        if name in rows:
            raise RecordingError(f"{file_name}: more than one signal maps to channel {name}")
        rows[name] = row
    missing = [name for name in CHANNELS if name not in rows]
    if missing:
        raise RecordingError(f"{file_name}: missing channels: {', '.join(missing)}")
    return [rows[name] for name in CHANNELS]


def load_recording(path: Path) -> Recording:
    raw = read_raw_edf(path, preload=True, verbose="ERROR")
    rate = raw.info["sfreq"]
    if rate != SOURCE_RATE_HZ:
        raise RecordingError(f"{path.name} is sampled at {rate:g} Hz, expected {SOURCE_RATE_HZ} Hz")
    rows = _channel_rows(raw.ch_names, path.name)
    return Recording(
        samples_uv=raw.get_data(picks=rows) * MICROVOLTS_PER_VOLT,
        sampling_rate_hz=rate,
        file_name=path.name,
        sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
    )
