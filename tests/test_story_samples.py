import hashlib
from pathlib import Path

import pytest

from schemas import Events, Profile, Story
from storyteller.prompts import PROMPT_VERSION
from storyteller.story import check_story

SAMPLES = Path(__file__).resolve().parents[1] / "data" / "samples"
SUBJECTS = ("Subject08", "Subject05", "Subject01")
PROFILES: tuple[Profile, ...] = ("researcher", "coach")


def committed(subject: str, profile: Profile) -> Story:
    return Story.model_validate_json((SAMPLES / subject / f"story.{profile}.json").read_bytes())


@pytest.mark.parametrize("subject", SUBJECTS)
@pytest.mark.parametrize("profile", PROFILES)
def test_committed_stories_match_their_events(subject: str, profile: Profile) -> None:
    document = (SAMPLES / subject / "events.json").read_bytes()
    story = committed(subject, profile)

    check_story(story, Events.model_validate_json(document), hashlib.sha256(document).hexdigest())
    assert story.profile == profile
    assert story.generation.prompt_version == PROMPT_VERSION


@pytest.mark.parametrize("profile", PROFILES)
def test_demo_stories_show_their_declared_behaviour(profile: Profile) -> None:
    def cited(subject: str) -> list[list[str]]:
        return [
            [ref.event_id for ref in chapter.evidence_refs]
            for chapter in committed(subject, profile).chapters
        ]

    assert cited("Subject08") == [[], ["evt-001", "evt-002"]]
    assert cited("Subject05") == [[], []]
    assert cited("Subject01") == [[], ["evt-001"], ["evt-002"]]
    assert "data_quality" in [n.kind for n in committed("Subject01", profile).notices]
