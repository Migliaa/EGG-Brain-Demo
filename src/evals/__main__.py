import argparse
import hashlib
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import get_args

from evals.grounding import evaluate
from schemas import EvalReport, Events, Profile, Story
from storyteller.story import publish


def _evaluate_session(session: Path, profiles: Sequence[Profile]) -> list[EvalReport]:
    document = (session / "events.json").read_bytes()
    events = Events.model_validate_json(document)
    events_sha256 = hashlib.sha256(document).hexdigest()
    reports = []
    for profile in profiles:
        file_name = f"story.{profile}.json"
        told = (session / file_name).read_bytes()
        story = Story.model_validate_json(told)
        if story.profile != profile:
            raise ValueError(f"{file_name} holds a {story.profile} story")
        reports.append(evaluate(story, events, hashlib.sha256(told).hexdigest(), events_sha256))
    return reports


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m evals",
        description="Check the stories of one session against its events.json.",
    )
    parser.add_argument("--session", type=Path, required=True, help="folder of the session")
    parser.add_argument("--profile", choices=get_args(Profile), help="default: every profile")
    options = parser.parse_args(argv)
    profiles: tuple[Profile, ...] = (options.profile,) if options.profile else get_args(Profile)
    try:
        reports = _evaluate_session(options.session, profiles)
        documents = {
            f"eval_report.{report.profile}.json": report.model_dump_json(indent=2)
            for report in reports
        }
        publish(documents, options.session, "previous-reports-")
    except (OSError, ValueError) as error:
        print(f"evals: {error}", file=sys.stderr)
        return 2
    return 0 if all(report.verdict == "pass" for report in reports) else 1


if __name__ == "__main__":
    sys.exit(main())
