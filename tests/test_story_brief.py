import json
from typing import Any

import pytest

from schemas import Events
from storyteller.plan import plan_chapters
from storyteller.prompts import build_request
from synthetic_events import an_event, events_with, shift_and_peak


def brief_of(events: Events) -> Any:
    return json.loads(build_request(events, "researcher").brief)


def keys_of(value: object) -> set[str]:
    if isinstance(value, dict):
        return set(value) | {key for item in value.values() for key in keys_of(item)}
    if isinstance(value, list):
        return {key for item in value for key in keys_of(item)}
    return set()


def spans(events: Events) -> list[tuple[int, int, list[str]]]:
    return [
        (c.start_s, c.end_s, [event.event_id for event in c.events]) for c in plan_chapters(events)
    ]


def test_model_request_holds_no_window_series() -> None:
    events = events_with(
        [an_event(1, "workload_peak", "workload", [12, 13], 5.25)],
        scores={(12, "workload"): 5.25, (13, "workload"): 3.125, (20, "engagement"): 1.875},
    )

    request = build_request(events, "researcher")

    assert keys_of(json.loads(request.brief)) == {
        "session",
        "duration_s",
        "segments",
        "condition",
        "start_s",
        "end_s",
        "quality",
        "status",
        "clean_rest_windows",
        "rest_windows",
        "clean_task_windows",
        "task_windows",
        "flagged_windows",
        "detection_rule",
        "z_threshold",
        "min_consecutive_windows",
        "transition_windows",
        "window_s",
        "step_s",
        "chapters",
        "chapter_id",
        "holds_flagged_windows",
        "holds_crossings_without_event",
        "events",
        "event_id",
        "type",
        "metric",
        "timestamp_s",
        "metric_value",
        "value_kind",
        "threshold_used",
        "primary_region",
        "confidence",
    }
    assert "3.125" not in request.brief + request.system
    assert "1.875" not in request.brief + request.system


def test_each_profile_sends_its_own_register() -> None:
    researcher = build_request(shift_and_peak(), "researcher")
    coach = build_request(shift_and_peak(), "coach")

    shared, researcher_register = researcher.system.split("\n\nReader: ")
    assert coach.system.startswith(f"{shared}\n\nReader: ")
    assert researcher.brief == coach.brief
    assert "researcher" in researcher_register
    assert "coach" in coach.system.split("\n\nReader: ")[1]
    assert "diagnosis" in shared
    assert "probable, with may, suggests, appears or is consistent with" in shared


def test_overlapping_events_are_told_as_one_chapter() -> None:
    assert spans(shift_and_peak()) == [(0, 45, []), (45, 80, ["evt-001", "evt-002"])]
    shift, peak = brief_of(shift_and_peak())["chapters"][1]["events"]
    assert shift["part_of"] == "evt-002"
    assert "part_of" not in peak


def test_touching_or_separate_events_do_not_merge() -> None:
    events = events_with(
        [
            an_event(1, "workload_peak", "workload", [12, 13], 3.0),
            an_event(2, "workload_peak", "workload", [15, 16], 3.0),
            an_event(3, "workload_peak", "workload", [19, 20], 3.0),
        ],
        scores={(index, "workload"): 3.0 for index in (12, 13, 15, 16, 19, 20)},
    )

    assert spans(events) == [
        (0, 60, []),
        (60, 75, ["evt-001"]),
        (75, 90, ["evt-002"]),
        (95, 110, ["evt-003"]),
    ]


def test_an_event_inside_a_longer_one_does_not_end_the_episode() -> None:
    events = events_with(
        [
            an_event(1, "workload_peak", "workload", [12, 13, 14, 15, 16, 17], 3.0),
            an_event(2, "engagement_drop", "engagement", [13, 14], -3.0, -2.0),
            an_event(3, "engagement_drop", "engagement", [17, 18], -3.0, -2.0),
        ],
        scores={(index, "workload"): 3.0 for index in range(12, 18)}
        | {(index, "engagement"): -3.0 for index in (13, 14, 17, 18)},
    )

    assert spans(events) == [(0, 60, []), (60, 100, ["evt-001", "evt-002", "evt-003"])]


def test_opening_chapter_ends_where_an_early_episode_starts() -> None:
    from_the_start = events_with(
        [an_event(1, "workload_peak", "workload", [0, 1], 3.0)],
        scores={(0, "workload"): 3.0, (1, "workload"): 3.0},
    )

    assert spans(from_the_start) == [(0, 15, ["evt-001"])]


def test_opening_chapter_never_reaches_past_the_rest_segment() -> None:
    late = events_with(
        [an_event(1, "workload_peak", "workload", [14, 15], 3.0)],
        scores={(14, "workload"): 3.0, (15, "workload"): 3.0},
    )

    assert spans(late) == [(0, 60, []), (70, 85, ["evt-001"])]


@pytest.mark.parametrize(
    ("metric", "threshold", "indices", "part_of"),
    [
        ("workload", 2.0, [12, 13], "evt-002"),
        ("engagement", 2.0, [12, 13], None),
        ("workload", -2.0, [12, 13], None),
        ("workload", 2.0, [17, 18], None),
    ],
)
def test_only_a_matching_excursion_absorbs_a_transition(
    metric: str, threshold: float, indices: list[int], part_of: str | None
) -> None:
    events = events_with(
        [
            an_event(1, "state_transition", "workload", [12, 13, 15, 16], -3.5),
            an_event(2, "workload_peak", metric, indices, 3.0, threshold),
        ],
        scores={(index, metric): 3.0 for index in indices},
    )

    told = [event for chapter in brief_of(events)["chapters"] for event in chapter["events"]]

    assert told[0].get("part_of") == part_of


def test_session_without_events_gets_chapters_without_evidence() -> None:
    events = events_with(scores={(1, "workload"): 2.0, (21, "engagement"): 2.1}, flagged=[5])

    assert spans(events) == [(0, 60, []), (60, 120, [])]
    rest, task = brief_of(events)["chapters"]
    assert rest["holds_crossings_without_event"] and task["holds_crossings_without_event"]
    assert rest["holds_flagged_windows"] and not task["holds_flagged_windows"]


def test_a_sustained_rise_the_rule_ignores_is_not_called_brief() -> None:
    events = events_with(scores={(index, "engagement"): 3.0 for index in range(12, 23)})

    task = brief_of(events)["chapters"][1]
    rules = " ".join(build_request(events, "coach").system.split())

    assert task["holds_crossings_without_event"] and not task["events"]
    assert "a direction the rule does not detect" in rules
    assert "do not call them brief" in rules


def test_window_cited_by_an_event_is_not_a_crossing_without_event() -> None:
    brief = brief_of(shift_and_peak())

    assert [c["holds_crossings_without_event"] for c in brief["chapters"]] == [False, False]
    quiet = brief_of(events_with(scores={(1, "workload"): -1.999}))
    assert not quiet["chapters"][0]["holds_crossings_without_event"]


def test_a_crossing_marks_only_the_chapters_it_shares_time_with() -> None:
    brief = brief_of(events_with(scores={(1, "workload"): 2.5}))

    assert [c["holds_crossings_without_event"] for c in brief["chapters"]] == [True, False]
