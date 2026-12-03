import argparse
import hashlib
import os
import sys
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import get_args

from schemas import Events, Profile
from storyteller.azure_model import ENV_FILE, AzureStoryModel, read_settings
from storyteller.model import StoryModel
from storyteller.story import build_story, write_stories

Connect = Callable[[Mapping[str, str]], StoryModel]


def main(
    argv: Sequence[str] | None = None,
    connect: Connect = AzureStoryModel.from_environment,
    env_file: Path = ENV_FILE,
) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m storyteller",
        description="Write the stories of one session from its events.json.",
    )
    parser.add_argument("--events", type=Path, required=True, help="events.json of the session")
    parser.add_argument("--out", type=Path, required=True, help="output folder")
    parser.add_argument("--profile", choices=get_args(Profile), help="default: every profile")
    options = parser.parse_args(argv)
    profiles: tuple[Profile, ...] = (options.profile,) if options.profile else get_args(Profile)
    try:
        document = options.events.read_bytes()
        events = Events.model_validate_json(document)
        events_sha256 = hashlib.sha256(document).hexdigest()
        model = connect(read_settings(os.environ, env_file))
        stories = [build_story(events, events_sha256, profile, model) for profile in profiles]
        write_stories(stories, options.out)
    except (OSError, ValueError) as error:
        print(f"storyteller: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
