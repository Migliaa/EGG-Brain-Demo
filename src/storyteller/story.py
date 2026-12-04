import warnings
from collections.abc import Mapping, Sequence
from pathlib import Path
from shutil import copy2, rmtree
from tempfile import mkdtemp

from schemas import Events, Profile, Story
from storyteller.model import StoryModel
from storyteller.plan import notices, plan_chapters
from storyteller.prompts import PROMPT_VERSION, build_request
from storyteller.rules import check_text

PROVIDER = "azure-ai-foundry"


def check_story(story: Story, events: Events, events_sha256: str) -> None:
    if story.generation.events_sha256 != events_sha256:
        raise ValueError("the story was built from another events.json")
    if story.session_id != events.session.subject_id:
        raise ValueError("the story belongs to another session")
    if story.quality_status != events.quality.status or story.notices != notices(events):
        raise ValueError("the quality status or the notices differ from the events")
    planned = [(c.chapter_id, c.start_s, c.end_s, list(c.evidence)) for c in plan_chapters(events)]
    told = [(c.chapter_id, c.start_s, c.end_s, c.evidence_refs) for c in story.chapters]
    if told != planned:
        raise ValueError("the chapters or their evidence differ from the events")
    for chapter in story.chapters:
        cited = frozenset(ref.event_id for ref in chapter.evidence_refs)
        check_text(chapter.chapter_id, chapter.title, chapter.narrative, cited)


def build_story(events: Events, events_sha256: str, profile: Profile, model: StoryModel) -> Story:
    plan = plan_chapters(events)
    reply = model.draft(build_request(events, profile))
    drafted = [chapter.chapter_id for chapter in reply.draft.chapters]
    expected = [chapter.chapter_id for chapter in plan]
    if drafted != expected:
        raise ValueError(f"the draft holds the chapters {drafted} instead of {expected}")
    story = Story.model_validate(
        {
            "schema_version": 1,
            "session_id": events.session.subject_id,
            "profile": profile,
            "quality_status": events.quality.status,
            "generation": {
                "provider": PROVIDER,
                "served_model": reply.served_model,
                "prompt_version": PROMPT_VERSION,
                "events_sha256": events_sha256,
            },
            "notices": notices(events),
            "chapters": [
                {
                    **prose.model_dump(),
                    "start_s": chapter.start_s,
                    "end_s": chapter.end_s,
                    "evidence_refs": chapter.evidence,
                }
                for chapter, prose in zip(plan, reply.draft.chapters, strict=True)
            ],
        }
    )
    check_story(story, events, events_sha256)
    return story


def _restore(replaced: Sequence[Path], backups: Path) -> list[str]:
    unrestored = []
    for target in replaced:
        backup = backups / target.name
        try:
            if backup.exists():
                backup.replace(target)
            else:
                target.unlink()
        except OSError:
            unrestored.append(target.name)
    return unrestored


def _discard(folder: Path) -> None:
    try:
        rmtree(folder)
    except OSError as error:
        warnings.warn(f"could not remove {folder}: {error}", stacklevel=2)


def _replace_all(
    staging: Path, out_dir: Path, file_names: Sequence[str], backup_prefix: str
) -> None:
    backups = Path(mkdtemp(prefix=backup_prefix, dir=out_dir))
    replaced: list[Path] = []
    try:
        for file_name in file_names:
            if (out_dir / file_name).exists():
                copy2(out_dir / file_name, backups / file_name)
        for file_name in file_names:
            (staging / file_name).replace(out_dir / file_name)
            replaced.append(out_dir / file_name)
    except OSError as error:
        if unrestored := _restore(replaced, backups):
            raise OSError(
                f"{error}; could not restore {', '.join(unrestored)}: "
                f"the previous files are kept in {backups}"
            ) from error
        _discard(backups)
        raise
    _discard(backups)


def publish(documents: Mapping[str, str], out_dir: Path, backup_prefix: str) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    staging = Path(mkdtemp(dir=out_dir))
    try:
        for file_name, document in documents.items():
            (staging / file_name).write_bytes(f"{document}\n".encode())
        _replace_all(staging, out_dir, list(documents), backup_prefix)
    finally:
        _discard(staging)


def write_stories(stories: Sequence[Story], out_dir: Path) -> None:
    documents = {
        f"story.{story.profile}.json": story.model_dump_json(indent=2) for story in stories
    }
    publish(documents, out_dir, "previous-stories-")
