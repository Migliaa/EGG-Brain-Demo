import math
import statistics

import pytest

from event_detector.report import build_events
from schemas import Events, Metrics
from synthetic_metrics import POWER, REST_PATTERN, at_z, build_metrics

HIGH = {14: at_z(4), 15: at_z(4)}
LOW = {14: at_z(-4), 15: at_z(-4)}


def detect(metrics: Metrics) -> Events:
    return build_events(metrics, "0" * 64)


def test_baseline_uses_only_clean_rest_windows() -> None:
    rest = {index: math.exp(index / 10) for index in range(11)}

    first = detect(build_metrics(workload=rest, flagged=[3])).baseline_stats
    outside = {3: 900.0, 11: 800.0, 12: 700.0, 22: 600.0}
    second = detect(build_metrics(workload=rest | outside, flagged=[3])).baseline_stats

    assert first.window_indices == [0, 1, 2, 4, 5, 6, 7, 8, 9, 10]
    assert first.workload.mean == pytest.approx(0.52, abs=1e-5)
    assert first.workload.std == pytest.approx(math.sqrt(1.056 / 9), abs=1e-5)
    assert second == first


def test_scores_are_log_z_scores_and_null_on_flagged_windows() -> None:
    theta = {index: POWER * at_z(step) for index, step in enumerate(REST_PATTERN)}
    theta[14] = POWER * at_z(4)
    metrics = build_metrics(
        workload={14: at_z(3.5)},
        engagement={14: at_z(-2.5)},
        flagged=[16],
        powers={("frontal", "theta"): theta},
    )

    windows = detect(metrics).windows

    ratios = [math.log(POWER / (POWER + theta[index])) for index in range(11)]
    ratio = math.log(POWER / (POWER + theta[14]))
    expected = (ratio - statistics.mean(ratios)) / statistics.stdev(ratios)
    frontal = windows[14].regions["frontal"]
    assert windows[14].workload_z == pytest.approx(3.5, abs=1e-3)
    assert windows[14].engagement_z == pytest.approx(-2.5, abs=1e-3)
    assert frontal.theta_z == pytest.approx(4, abs=1e-3)
    assert frontal.engagement_z == pytest.approx(expected, abs=1e-2)
    assert (windows[16].workload_z, windows[16].engagement_z) == (None, None)
    assert all(
        score is None
        for region in windows[16].regions.values()
        for score in region.model_dump().values()
    )


def test_too_few_clean_rest_windows_yield_no_scores() -> None:
    short = detect(build_metrics(workload=HIGH, flagged=range(3, 11)))
    enough = detect(build_metrics(workload=HIGH, flagged=range(4, 11)))

    assert short.quality.status == "insufficient_baseline"
    assert short.quality.clean_rest_windows == 3
    stats = short.baseline_stats.workload
    assert (stats.mean, stats.std, stats.status) == (None, None, "insufficient")
    assert short.baseline_stats.regions["frontal"].theta.status == "insufficient"
    assert all(w.workload_z is None and w.engagement_z is None for w in short.windows)
    assert short.events == []
    assert enough.baseline_stats.workload.status == "ok"
    assert enough.windows[14].workload_z is not None
    assert enough.events != []


def test_series_without_variance_is_degenerate() -> None:
    constant = {index: 1.0 for index in range(11)}

    events = detect(build_metrics(workload=constant | HIGH, engagement=LOW))

    assert events.baseline_stats.workload.status == "degenerate"
    assert all(window.workload_z is None for window in events.windows)
    assert events.baseline_stats.engagement.status == "ok"
    assert events.windows[14].engagement_z == pytest.approx(-4, abs=1e-3)
    assert {event.metric for event in events.events} == {"engagement"}


@pytest.mark.parametrize(
    ("flagged", "status"),
    [
        ([0, 1, 2, 3], "low_quality"),
        ([12, 13, 14, 15], "low_quality"),
        ([0, 1, 2, 11, 12, 13, 14], "ok"),
    ],
)
def test_session_with_many_flagged_windows_is_low_quality(flagged: list[int], status: str) -> None:
    quality = detect(build_metrics(flagged=flagged)).quality

    assert quality.status == status
    assert (quality.rest_windows, quality.task_windows) == (11, 11)
    assert quality.clean_rest_windows == 11 - len([i for i in flagged if i < 11])
    assert quality.clean_task_windows == 11 - len([i for i in flagged if i > 11])
    assert quality.flagged_windows == len(flagged)
