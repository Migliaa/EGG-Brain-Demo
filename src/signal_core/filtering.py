from dataclasses import replace

from mne.filter import filter_data, notch_filter

from signal_core.ingest import Recording

BANDPASS_HZ = (1.0, 40.0)
NOTCH_HZ = 50.0


def filter_recording(recording: Recording) -> Recording:
    band_passed = filter_data(
        recording.samples_uv,
        recording.sampling_rate_hz,
        *BANDPASS_HZ,
        method="fir",
        phase="zero",
        verbose="ERROR",
    )
    notched = notch_filter(
        band_passed,
        recording.sampling_rate_hz,
        NOTCH_HZ,
        method="fir",
        phase="zero",
        verbose="ERROR",
    )
    return replace(recording, samples_uv=notched)
