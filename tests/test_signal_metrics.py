from collections.abc import Mapping
from dataclasses import replace

import numpy as np
import pytest

from schemas import CHANNELS, Window
from signal_core.artifacts import flag_window
from signal_core.ingest import FloatArray
from signal_core.metrics import compute_metrics
from signal_core.session import Session, build_session
from synthetic_signals import on_every_channel, recording, rhythms, sinusoid

Amplitudes = tuple[float, float, float]


def quiet_session() -> Session:
    return build_session(
        "Subject99",
        recording(on_every_channel(rhythms(35000, 4, 4, 4)), "Subject99_1.edf"),
        recording(on_every_channel(rhythms(31000, 4, 4, 4)), "Subject99_2.edf"),
    )


def test_metrics_cover_the_session_in_23_windows() -> None:
    windows = compute_metrics(quiet_session()).windows

    assert [window.start_s for window in windows] == list(range(0, 111, 5))
    assert [window.index for window in windows] == list(range(23))
    assert all(window.end_s - window.start_s == 10 for window in windows)
    assert [window.condition for window in windows] == (
        ["rest"] * 11 + ["transition"] + ["task"] * 11
    )


def test_band_power_matches_known_sinusoids() -> None:
    session = build_session(
        "Subject99",
        recording(on_every_channel(rhythms(35000, 8, 6, 4)), "Subject99_1.edf"),
        recording(on_every_channel(rhythms(31000, 8, 6, 4)), "Subject99_2.edf"),
    )

    for window in compute_metrics(session).windows:
        for powers in window.channels.values():
            assert powers.theta == pytest.approx(32, rel=0.05)
            assert powers.alpha == pytest.approx(18, rel=0.05)
            assert powers.beta == pytest.approx(8, rel=0.05)


def test_band_edge_frequency_belongs_to_the_upper_band() -> None:
    session = build_session(
        "Subject99",
        recording(on_every_channel(sinusoid(8, 10, 35000)), "Subject99_1.edf"),
        recording(on_every_channel(sinusoid(8, 10, 31000)), "Subject99_2.edf"),
    )

    powers = compute_metrics(session).windows[0].channels["Fz"]

    assert (powers.theta, powers.alpha) == pytest.approx((50 * 0.133, 50 * 0.867), rel=0.05)


def first_window(amplitudes: Mapping[str, Amplitudes]) -> Window:
    groups: dict[str, Amplitudes] = {"F": (6, 2, 2), "P": (2, 4, 2), "T": (2, 2, 6)}
    groups |= {"O": (2, 6, 2), "C": (2, 2, 2)}
    filtered: FloatArray = np.stack(
        [rhythms(60000, *amplitudes.get(name, groups[name[0]])) for name in CHANNELS]
    )
    return compute_metrics(replace(quiet_session(), filtered_uv=filtered)).windows[0]


def test_regional_ratios_ignore_central_channels() -> None:
    base = first_window({})
    changed_center = first_window({name: (20, 20, 20) for name in ("C3", "C4", "Cz")})
    changed_f7_f8 = first_window({name: (12, 2, 2) for name in ("F7", "F8")})

    regions = base.regions
    assert (regions.frontal.theta, regions.frontal.alpha) == pytest.approx((18, 2))
    assert (regions.parietal.theta, regions.parietal.alpha) == pytest.approx((2, 8))
    assert (regions.temporal.alpha, regions.temporal.beta) == pytest.approx((2, 18))
    assert (regions.occipital.alpha, regions.occipital.beta) == pytest.approx((18, 2))
    assert base.workload == pytest.approx(18 / 8, rel=1e-5)
    assert base.engagement == pytest.approx(6 / (82 / 16 + 144 / 16), rel=1e-5)
    assert changed_center.channels["Cz"] != base.channels["Cz"]
    assert (changed_center.regions, changed_center.workload, changed_center.engagement) == (
        base.regions,
        base.workload,
        base.engagement,
    )
    assert changed_f7_f8.regions.frontal.theta == pytest.approx(234 / 7, rel=1e-5)
    assert changed_f7_f8.workload == pytest.approx(234 / 7 / 8, rel=1e-5)


def with_excursion(session: Session, half_height_uv: float) -> Session:
    filtered = session.filtered_uv.copy()
    sample = 32 * 500
    filtered[CHANNELS.index("Pz"), sample : sample + 2] = (half_height_uv, -half_height_uv)
    return replace(session, filtered_uv=filtered)


def test_artifact_window_is_flagged_with_its_channels() -> None:
    session = replace(quiet_session(), raw_uv=quiet_session().raw_uv * 1000)

    flagged = compute_metrics(with_excursion(session, 100)).windows
    below = compute_metrics(with_excursion(session, 60)).windows

    assert {w.index: w.artifact_channels for w in flagged if w.artifact_flag} == {
        5: ["Pz"],
        6: ["Pz"],
    }
    assert all(not w.artifact_channels for w in flagged if not w.artifact_flag)
    assert not any(window.artifact_flag or window.artifact_channels for window in below)

    samples = np.zeros((len(CHANNELS), 4))
    samples[:, :2] = (75, -75)
    assert flag_window(samples) == []
    samples[[0, 18], 1] = -75.001
    assert flag_window(samples) == ["Fp1", "O2"]
