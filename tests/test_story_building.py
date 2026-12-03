import json
from collections.abc import Callable
from typing import Any

import pytest
from pydantic import ValidationError

from schemas import Events, Story, StoryDraft
from storyteller.model import ModelReply, StoryRequest
from storyteller.story import build_story, check_story
from synthetic_events import StubModel, an_event, chapter_ids, events_with, shift_and_peak

EVENTS_SHA = "a" * 64
Chapters = list[dict[str, str]]


class DepartingModel:
    def __init__(self, depart: Callable[[Chapters], None]) -> None:
        self.depart = depart

    def draft(self, request: StoryRequest) -> ModelReply:
        chapters = [
            {"chapter_id": chapter_id, "title": "A title", "narrative": "A change may be seen."}
            for chapter_id in chapter_ids(request)
        ]
        self.depart(chapters)
        return ModelReply(StoryDraft.model_validate({"chapters": chapters}), "served-model-1")


def story_of(events: Events) -> Story:
    return build_story(events, EVENTS_SHA, "researcher", StubModel())


def test_evidence_refs_are_copied_from_events() -> None:
    events = events_with(
        [
            an_event(1, "state_transition", "workload", [9, 10, 12, 13], 3.5),
            an_event(2, "workload_peak", "workload", [12, 13, 14], 5.25),
            an_event(3, "engagement_drop", "engagement", [18, 19, 20], -4.5, -2.0),
        ],
        scores={
            (12, "workload"): 3.0,
            (13, "workload"): 5.25,
            (14, "workload"): 5.25,
            (18, "engagement"): -2.5,
            (19, "engagement"): -3.0,
            (20, "engagement"): -4.5,
        },
    )

    story = story_of(events)

    refs = [ref.model_dump() for chapter in story.chapters for ref in chapter.evidence_refs]
    assert [tuple(ref.values()) for ref in refs] == [
        ("evt-001", 60, 3.5, "mean_z_shift"),
        ("evt-002", 65, 5.25, "extreme_z"),
        ("evt-003", 100, -4.5, "extreme_z"),
    ]
    assert story.session_id == "Subject99"
    assert story.generation.events_sha256 == EVENTS_SHA
    assert story.generation.served_model == "served-model-1"


def test_peak_value_absent_from_its_windows_is_refused() -> None:
    events = events_with([an_event(1, "workload_peak", "workload", [12, 13], 9.0)])

    with pytest.raises(ValueError, match="evt-001"):
        story_of(events)


def replace_text(field: str, text: str) -> Callable[[Chapters], None]:
    def depart(chapters: Chapters) -> None:
        chapters[0][field] = text

    return depart


def drop_last(chapters: Chapters) -> None:
    chapters.pop()


def add_extra(chapters: Chapters) -> None:
    chapters.append(chapters[-1] | {"chapter_id": "ch-09"})


def repeat_first(chapters: Chapters) -> None:
    chapters[1] = dict(chapters[0])


CLINICAL_WORDS = (
    "diagnosis",
    "disorder",
    "disease",
    "patient",
    "symptoms",
    "Clinical",
    "treatment",
    "therapy",
    "medical",
    "ADHD",
    "dyscalculia",
    "anxiety",
    "depression",
    "impairment",
)
DEPARTURES = {
    "missing chapter": drop_last,
    "extra chapter": add_extra,
    "repeated chapter": repeat_first,
    "empty title": replace_text("title", "  "),
    "empty narrative": replace_text("narrative", ""),
    "long title": replace_text("title", "t" * 81),
    "long narrative": replace_text("narrative", "n" * 901),
    "event of another chapter": replace_text("narrative", "As evt-001 may show."),
    "unknown event in a title": replace_text("title", "EVT-7 appears"),
} | {word: replace_text("narrative", f"No {word} here.") for word in CLINICAL_WORDS}


@pytest.mark.parametrize("departure", DEPARTURES)
def test_draft_departing_from_the_plan_is_refused(departure: str) -> None:
    with pytest.raises(ValueError):
        build_story(
            shift_and_peak(), EVENTS_SHA, "researcher", DepartingModel(DEPARTURES[departure])
        )


def test_draft_at_the_limits_is_accepted() -> None:
    def depart(chapters: Chapters) -> None:
        chapters[1] |= {"title": "t" * 80, "narrative": "evt-002 " + "n" * 892}

    story = build_story(shift_and_peak(), EVENTS_SHA, "researcher", DepartingModel(depart))

    assert len(story.chapters[1].narrative) == 900


Document = dict[str, Any]


def unknown_event(story: Document) -> None:
    story["chapters"][1]["evidence_refs"][0]["event_id"] = "evt-009"


def other_timestamp(story: Document) -> None:
    story["chapters"][1]["evidence_refs"][0]["timestamp_s"] += 5


def other_value(story: Document) -> None:
    story["chapters"][1]["evidence_refs"][0]["metric_value"] += 0.001


def dropped_reference(story: Document) -> None:
    story["chapters"][1]["evidence_refs"].pop()


def other_boundary(story: Document) -> None:
    story["chapters"][0]["end_s"] -= 5


def other_notice(story: Document) -> None:
    story["notices"][0]["text"] = "All is continuous."


def other_hash(story: Document) -> None:
    story["generation"]["events_sha256"] = "b" * 64


def other_session(story: Document) -> None:
    story["session_id"] = "Subject00"


def clinical_prose(story: Document) -> None:
    story["chapters"][0]["narrative"] = "A diagnosis."


@pytest.mark.parametrize(
    "alter",
    [
        unknown_event,
        other_timestamp,
        other_value,
        dropped_reference,
        other_boundary,
        other_notice,
        other_hash,
        other_session,
        clinical_prose,
    ],
)
def test_story_departing_from_its_events_is_refused(alter: Callable[[Document], None]) -> None:
    events = shift_and_peak()
    document = json.loads(story_of(events).model_dump_json())
    check_story(Story.model_validate(document), events, EVENTS_SHA)
    alter(document)

    with pytest.raises(ValueError):
        check_story(Story.model_validate(document), events, EVENTS_SHA)


def overlapping(story: Document) -> None:
    story["chapters"][1]["start_s"] = 40


def reversed_order(story: Document) -> None:
    story["chapters"].reverse()


def past_the_end(story: Document) -> None:
    story["chapters"][1]["end_s"] = 125


def empty_interval(story: Document) -> None:
    story["chapters"][0]["end_s"] = 0


def referenced_twice(story: Document) -> None:
    refs = story["chapters"][1]["evidence_refs"]
    refs.append(refs[0])


def missing_notice(story: Document) -> None:
    story["notices"].pop()


def unannounced_quality(story: Document) -> None:
    story["quality_status"] = "low_quality"


@pytest.mark.parametrize(
    "alter",
    [
        overlapping,
        reversed_order,
        past_the_end,
        empty_interval,
        referenced_twice,
        missing_notice,
        unannounced_quality,
    ],
)
def test_story_schema_refuses_impossible_stories(alter: Callable[[Document], None]) -> None:
    document = json.loads(story_of(shift_and_peak()).model_dump_json())
    alter(document)

    with pytest.raises(ValidationError):
        Story.model_validate(document)


def test_profiles_share_chapters_and_evidence() -> None:
    model = StubModel()
    researcher = build_story(shift_and_peak(), EVENTS_SHA, "researcher", model)
    coach = build_story(shift_and_peak(), EVENTS_SHA, "coach", model)

    def without_prose(story: Story) -> Document:
        document = story.model_dump()
        for chapter in document["chapters"]:
            del chapter["title"], chapter["narrative"]
        del document["profile"]
        return document

    assert (researcher.profile, coach.profile) == ("researcher", "coach")
    assert without_prose(researcher) == without_prose(coach)
    assert researcher.chapters[0].title != coach.chapters[0].title


@pytest.mark.parametrize("status", ["ok", "low_quality", "insufficient_baseline"])
def test_session_that_is_not_ok_carries_a_reliability_notice(status: str) -> None:
    events = events_with(status=status)
    quality = events.quality.model_copy(
        update={"clean_rest_windows": 3, "clean_task_windows": 7, "task_windows": 11}
    )

    story = story_of(events.model_copy(update={"quality": quality}))

    kinds = [notice.kind for notice in story.notices]
    if status == "ok":
        assert kinds == ["spliced_session", "non_clinical"]
    else:
        assert kinds == ["spliced_session", "non_clinical", "data_quality"]
        assert "3 of 11 rest windows" in story.notices[2].text
        assert "7 of 11 task windows" in story.notices[2].text
    assert story.quality_status == status
