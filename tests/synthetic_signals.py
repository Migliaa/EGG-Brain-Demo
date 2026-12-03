from collections.abc import Mapping, Sequence
from pathlib import Path

import numpy as np

from schemas import CHANNELS, SOURCE_RATE_HZ
from signal_core.ingest import FloatArray, Recording

DATASET_NAMES: tuple[str, ...] = ("Fp1", "Fp2", "F3", "F4", "F7", "F8", "T3", "T4", "C3", "C4")
DATASET_NAMES += ("T5", "T6", "P3", "P4", "O1", "O2", "Fz", "Cz", "Pz", "A2-A1")
DATASET_LABELS = (*(f"EEG {name}" for name in DATASET_NAMES), "ECG ECG")

DIGITAL_LIMIT = 32000
PHYSICAL_LIMIT_UV = 3200


def sinusoid(
    frequency_hz: float, amplitude_uv: float, samples: int, rate_hz: float = SOURCE_RATE_HZ
) -> FloatArray:
    times = np.arange(samples) / rate_hz
    return np.asarray(amplitude_uv * np.sin(2 * np.pi * frequency_hz * times), dtype=np.float64)


def rhythms(samples: int, theta_uv: float, alpha_uv: float, beta_uv: float) -> FloatArray:
    return (
        sinusoid(6, theta_uv, samples)
        + sinusoid(10, alpha_uv, samples)
        + sinusoid(20, beta_uv, samples)
    )


def on_every_channel(trace: FloatArray) -> FloatArray:
    return np.tile(trace, (len(CHANNELS), 1))


def recording(samples_uv: FloatArray, file_name: str = "Subject99_1.edf") -> Recording:
    return Recording(samples_uv, SOURCE_RATE_HZ, file_name, "0" * 64)


def edf_field(value: object, width: int) -> bytes:
    text = str(value)
    assert len(text) <= width, text
    return text.ljust(width).encode("ascii")


def write_edf(
    path: Path,
    labels: Sequence[str],
    samples_uv: FloatArray,
    rate_hz: int = SOURCE_RATE_HZ,
    slower_rates_hz: Mapping[str, int] | None = None,
) -> Path:
    channels, samples = samples_uv.shape
    assert channels == len(labels) and samples % rate_hz == 0
    records = samples // rate_hz
    rates = [(slower_rates_hz or {}).get(label, rate_hz) for label in labels]
    header = [
        edf_field(0, 8),
        edf_field("synthetic", 80),
        edf_field("synthetic", 80),
        edf_field("01.01.01", 8),
        edf_field("00.00.00", 8),
        edf_field(256 * (channels + 1), 8),
        edf_field("", 44),
        edf_field(records, 8),
        edf_field(1, 8),
        edf_field(channels, 4),
    ]
    per_signal: list[tuple[Sequence[object], int]] = [
        (labels, 16),
        ([""] * channels, 80),
        (["uV"] * channels, 8),
        ([-PHYSICAL_LIMIT_UV] * channels, 8),
        ([PHYSICAL_LIMIT_UV] * channels, 8),
        ([-DIGITAL_LIMIT] * channels, 8),
        ([DIGITAL_LIMIT] * channels, 8),
        ([""] * channels, 80),
        (rates, 8),
        ([""] * channels, 32),
    ]
    header += [edf_field(value, width) for values, width in per_signal for value in values]
    digital = np.round(samples_uv * DIGITAL_LIMIT / PHYSICAL_LIMIT_UV).astype("<i2")
    traces = [trace[:: rate_hz // rate] for trace, rate in zip(digital, rates, strict=True)]
    blocks = [
        trace[record * rate : (record + 1) * rate].tobytes()
        for record in range(records)
        for trace, rate in zip(traces, rates, strict=True)
    ]
    path.write_bytes(b"".join(header + blocks))
    return path


def dataset_samples(seconds: int, rate_hz: int = SOURCE_RATE_HZ) -> FloatArray:
    samples = seconds * rate_hz
    return np.stack(
        [
            sinusoid(6, 5 + index % 4, samples, rate_hz)
            + sinusoid(10, 8 + index % 3, samples, rate_hz)
            + sinusoid(20, 3 + index % 5, samples, rate_hz)
            for index in range(len(DATASET_LABELS))
        ]
    )


def write_pair(folder: Path, subject: str = "Subject99") -> tuple[Path, Path]:
    folder.mkdir(parents=True, exist_ok=True)
    rest = write_edf(folder / f"{subject}_1.edf", DATASET_LABELS, dataset_samples(70))
    task = write_edf(folder / f"{subject}_2.edf", DATASET_LABELS, dataset_samples(62))
    return rest, task
