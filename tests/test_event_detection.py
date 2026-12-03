from collections.abc import Callable
from typing import Any

import pytest

from event_detector.baseline import assess_quality, fit_baseline, score
from event_detector.detect import detect as detect_events
from event_detector.report import build_events
from schemas import Event, Events, Metrics
from synthetic_metrics import POWER, at_z, build_metrics


def detect(metrics: Metrics) -> Events:
    return build_events(metrics, "0" * 64)


def z(**scores: float) -> dict[int, float]:
    return {int(name.removeprefix("w")): at_z(score) for name, score in scores.items()}


def span(first: int, last: int, score: float) -> dict[int, float]:
    return {index: at_z(score) for index in range(first, last + 1)}


def of_type(metrics: Metrics, event_type: str) -> list[Event]:
    return [event for event in detect(metrics).events if event.type == event_type]


def transitions(metrics: Metrics) -> list[Event]:
    return of_type(metrics, "state_transition")


def test_consecutive_windows_beyond_threshold_form_one_event() -> None:
    metrics = build_metrics(workload=z(w14=2, w15=3.5, w16=2.5, w19=5))

    [peak] = of_type(metrics, "workload_peak")

    assert (peak.metric, peak.start_s, peak.end_s) == ("workload", 70, 90)
    assert peak.window_indices == [14, 15, 16]
    assert (peak.peak_value, peak.threshold_used) == (3.5, 2)
    assert of_type(build_metrics(workload=z(w14=1.99, w15=3.5)), "workload_peak") == []


def test_engagement_drop_is_detected() -> None:
    metrics = build_metrics(engagement=z(w14=-2, w15=-4))

    [drop] = of_type(metrics, "engagement_drop")

    assert (drop.metric, drop.start_s, drop.end_s) == ("engagement", 70, 85)
    assert (drop.peak_value, drop.threshold_used) == (-4, -2)
    assert of_type(metrics, "workload_peak") == []


def test_flagged_windows_never_support_an_event() -> None:
    inside = build_metrics(workload=span(14, 15, 4), flagged=[14, 15])
    single = build_metrics(workload=span(13, 15, 4), flagged=[14])
    split = build_metrics(workload=span(13, 17, 4), flagged=[15])

    assert detect(inside).events == []
    assert of_type(single, "workload_peak") == []
    assert [peak.window_indices for peak in of_type(split, "workload_peak")] == [[13, 14], [16, 17]]


def transitions_of_scores(workload_z: dict[int, float]) -> list[Event]:
    metrics = build_metrics()
    baseline = fit_baseline(metrics)
    scores = [
        window.model_copy(update={"workload_z": workload_z.get(window.index, 0.0)})
        for window in score(metrics, baseline)
    ]
    found = detect_events(metrics, baseline, scores, assess_quality(metrics))
    return [event for event in found if event.type == "state_transition"]


def test_state_transition_needs_two_clean_windows_on_each_side() -> None:
    [step] = transitions(build_metrics(workload=span(12, 22, 4)))
    [later] = transitions(build_metrics(workload=span(12, 13, 2.5) | span(14, 22, 6)))
    [_, back] = transitions(build_metrics(workload=span(12, 16, 4)))
    [first] = transitions_of_scores({0: 4, 1: 4})
    [last] = transitions(build_metrics(workload=span(21, 22, 4)))
    [fall] = transitions(build_metrics(engagement=span(12, 22, -4)))

    assert (step.start_s, step.end_s, step.window_indices) == (45, 75, [9, 10, 12, 13])
    assert (step.peak_value, step.threshold_used) == (4.5, 2)
    assert (later.start_s, later.peak_value) == (50, 4.25)
    assert (back.start_s, back.peak_value, back.threshold_used) == (70, -4, 2)
    assert (first.start_s, first.end_s) == (0, 30)
    assert (last.start_s, last.end_s) == (90, 120)
    assert (fall.metric, fall.start_s) == ("engagement", 50)
    assert (fall.peak_value, fall.threshold_used) == (-4, -2)
    for flagged in (10, 13):
        assert transitions(build_metrics(workload=span(12, 22, 4), flagged=[flagged])) == []
    assert transitions(build_metrics(workload=span(12, 22, 1.9))) == []
    assert transitions_of_scores({index: -3 if index < 11 else 3 for index in range(23)}) == []


def powers(**values: dict[int, float]) -> dict[tuple[str, str], dict[int, float]]:
    return {
        (region, band): {index: POWER * at_z(move) for index, move in moves.items()}
        for name, moves in values.items()
        for region, band in [name.split("_")]
    }


def regions_of(metrics: Metrics, event_type: str) -> list[str]:
    return [event.primary_region for event in of_type(metrics, event_type)]


def test_primary_region_follows_the_largest_move() -> None:
    peak = z(w14=3, w15=4)
    frontal = powers(frontal_theta={14: 1, 15: 5}, parietal_alpha={14: -9, 15: -2})
    parietal = powers(frontal_theta={14: 9, 15: 2}, parietal_alpha={14: -1, 15: -5})
    drop = powers(frontal_beta={15: -1}, temporal_beta={15: -5}, occipital_beta={15: 9})
    step = span(12, 22, 4)
    averaged = powers(frontal_theta={12: 6, 13: 0, 9: 20}, parietal_alpha={12: -2, 13: -5, 10: -20})
    returning = span(12, 16, 4)
    left_behind = powers(
        frontal_theta={14: 5, 15: 5}, parietal_alpha={14: -2, 15: -2, 17: -20, 18: -20}
    )
    falling = span(12, 22, -4)
    below = powers(frontal_theta={12: -2, 13: -2}, parietal_alpha={12: 5, 13: 5})

    assert regions_of(build_metrics(workload=peak, powers=frontal), "workload_peak") == ["frontal"]
    assert regions_of(build_metrics(workload=peak, powers=parietal), "workload_peak") == [
        "parietal"
    ]
    assert regions_of(build_metrics(workload=peak), "workload_peak") == ["frontal"]
    drops = build_metrics(engagement=z(w14=-3, w15=-4), powers=drop)
    assert regions_of(drops, "engagement_drop") == ["temporal"]
    assert regions_of(build_metrics(workload=step, powers=averaged), "state_transition") == [
        "parietal"
    ]
    assert regions_of(build_metrics(workload=returning, powers=left_behind), "state_transition")[
        1
    ] == ("frontal")
    assert regions_of(build_metrics(workload=falling, powers=below), "state_transition") == [
        "parietal"
    ]


def confidences(metrics: Metrics, event_type: str) -> list[str]:
    return [event.confidence for event in of_type(metrics, event_type)]


def test_confidence_follows_quality_and_strength() -> None:
    strong = build_metrics(workload=z(w14=2.5, w15=3, w16=2.5))
    weaker = build_metrics(workload=z(w14=2.5, w15=2.999, w16=2.5))
    short = build_metrics(workload=span(14, 15, 5))
    sharp = build_metrics(workload=span(17, 22, 3))
    mild = build_metrics(workload=span(17, 22, 2.9))
    poor = build_metrics(workload=span(14, 18, 5), flagged=[0, 1, 2, 3])
    fall = build_metrics(engagement=span(17, 22, -3))

    assert confidences(strong, "workload_peak") == ["high"]
    assert confidences(weaker, "workload_peak") == ["medium"]
    assert confidences(short, "workload_peak") == ["medium"]
    assert confidences(sharp, "state_transition") == ["high"]
    assert confidences(mild, "state_transition") == ["medium"]
    assert confidences(fall, "engagement_drop") == ["high"]
    assert confidences(fall, "state_transition") == ["high"]
    assert {event.confidence for event in detect(poor).events} == {"low"}
    assert len(detect(poor).events) == 3


def test_events_are_numbered_in_time_order() -> None:
    metrics = build_metrics(workload=span(17, 18, 4), engagement=span(13, 14, -4))
    together = build_metrics(workload=span(13, 14, 4), engagement=span(13, 14, -4))

    events = detect(metrics).events

    assert [(event.event_id, event.start_s, event.type) for event in events] == [
        ("evt-001", 50, "state_transition"),
        ("evt-002", 65, "engagement_drop"),
        ("evt-003", 65, "state_transition"),
        ("evt-004", 70, "state_transition"),
        ("evt-005", 85, "state_transition"),
        ("evt-006", 85, "workload_peak"),
    ]
    assert [event.metric for event in transitions(together)[:2]] == ["engagement", "workload"]


def cite_flagged(document: dict[str, Any]) -> None:
    document["events"][0]["window_indices"] = [20, 21]


def cite_unscored(document: dict[str, Any]) -> None:
    document["windows"][14]["workload_z"] = None


def cite_missing(document: dict[str, Any]) -> None:
    document["events"][0]["window_indices"] = [22, 23]


def score_flagged(document: dict[str, Any]) -> None:
    document["windows"][20]["engagement_z"] = 1.0


def score_flagged_region(document: dict[str, Any]) -> None:
    document["windows"][20]["regions"]["parietal"]["alpha_z"] = 1.0


def lose_baseline(document: dict[str, Any]) -> None:
    document["quality"]["status"] = "insufficient_baseline"


def shuffle_windows(document: dict[str, Any]) -> None:
    document["windows"].reverse()


@pytest.mark.parametrize(
    "corrupt",
    [
        cite_flagged,
        cite_unscored,
        cite_missing,
        score_flagged,
        score_flagged_region,
        lose_baseline,
        shuffle_windows,
    ],
)
def test_schema_refuses_events_on_unusable_windows(
    corrupt: Callable[[dict[str, Any]], None],
) -> None:
    document = detect(build_metrics(workload=span(14, 15, 4), flagged=[20])).model_dump()
    Events.model_validate(document)

    corrupt(document)

    with pytest.raises(ValueError):
        Events.model_validate(document)
