from typing import Any

from schemas import Events, Profile, Story
from storyteller.story import build_story
from synthetic_events import StubModel, shift_and_peak

EVENTS_SHA = "a" * 64

Document = dict[str, Any]


def rewritten(story: Story, chapter: int, field: str, text: str) -> Story:
    document = story.model_dump(mode="json")
    document["chapters"][chapter][field] = text
    return Story.model_validate(document)


def a_story(
    events: Events | None = None, profile: Profile = "researcher", events_sha256: str = EVENTS_SHA
) -> Story:
    story = build_story(events or shift_and_peak(), events_sha256, profile, StubModel())
    for chapter in range(len(story.chapters)):
        story = rewritten(story, chapter, "title", "A reading")
    return story
