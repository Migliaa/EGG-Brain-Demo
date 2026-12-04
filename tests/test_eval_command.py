import hashlib
import os
import shutil
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from shutil import copy

import pytest
from pydantic import ValidationError

from evals.__main__ import main
from schemas import EvalReport, Profile
from storyteller import story as publication
from synthetic_events import an_event, events_with, shift_and_peak
from synthetic_stories import Document, a_story, rewritten

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
SAMPLES = REPOSITORY_ROOT / "data" / "samples"
SUBJECTS = ("Subject08", "Subject05", "Subject01")
PROFILES: tuple[Profile, ...] = ("researcher", "coach")
STORIES = [f"story.{profile}.json" for profile in PROFILES]
REPORTS = [f"eval_report.{profile}.json" for profile in PROFILES]


def passing_report() -> Document:
    return {
        "schema_version": 1,
        "session_id": "Subject99",
        "profile": "coach",
        "quality_status": "ok",
        "verdict": "pass",
        "inputs": {"events_sha256": "a" * 64, "story_sha256": "b" * 64},
        "checked": {"values": 0, "timestamps": 0, "event_ids": 0, "evidence_refs": 0},
        "violations": [],
    }


def a_violation(kind: str, chapter_id: str | None, field: str | None) -> Document:
    return {"kind": kind, "chapter_id": chapter_id, "field": field, "detail": "9.9"}


CONTRADICTIONS: dict[str, Document] = {
    "pass with a violation": {"violations": [a_violation("value", "ch-01", "title")]},
    "fail without violations": {"verdict": "fail"},
    **{
        case: {"verdict": "fail", "violations": [a_violation(*location)]}
        for case, location in {
            "story rule in a chapter": ("story_contract", "ch-01", None),
            "story rule in a field": ("story_contract", None, "title"),
            "value without a chapter": ("value", None, "title"),
            "value without a field": ("value", "ch-01", None),
        }.items()
    },
}


@pytest.mark.parametrize("contradiction", CONTRADICTIONS)
def test_report_schema_refuses_contradictory_reports(contradiction: str) -> None:
    EvalReport.model_validate(passing_report())

    with pytest.raises(ValidationError):
        EvalReport.model_validate(passing_report() | CONTRADICTIONS[contradiction])


def run_python(arguments: list[str], cwd: Path, hash_seed: str) -> str:
    environment = os.environ | {
        "PYTHONHASHSEED": hash_seed,
        "PYTHONPATH": str(REPOSITORY_ROOT / "src"),
    }
    return subprocess.run(
        [sys.executable, *arguments],
        env=environment,
        cwd=cwd,
        check=True,
        capture_output=True,
        text=True,
    ).stdout


def reproduce(subject: str, session: Path, hash_seed: str) -> list[bytes]:
    session.mkdir()
    for name in ["events.json", *STORIES]:
        copy(SAMPLES / subject / name, session / name)
    run_python(["-m", "evals", "--session", str(session)], session.parent, hash_seed)
    return [(session / name).read_bytes() for name in REPORTS]


@pytest.mark.parametrize("subject", SUBJECTS)
def test_committed_reports_are_reproduced_from_committed_artifacts(
    tmp_path: Path, subject: str
) -> None:
    first = reproduce(subject, tmp_path / "first", "1")
    second = reproduce(subject, tmp_path / "second folder", "2")

    committed = [(SAMPLES / subject / name).read_bytes() for name in REPORTS]
    assert first == second == committed
    for profile, document in zip(PROFILES, committed, strict=True):
        report = EvalReport.model_validate_json(document)
        story = (SAMPLES / subject / f"story.{profile}.json").read_bytes()
        assert (report.session_id, report.profile, report.verdict) == (subject, profile, "pass")
        assert report.inputs.story_sha256 == hashlib.sha256(story).hexdigest()


def test_evals_load_no_model_or_settings_library(tmp_path: Path) -> None:
    probe = "import sys, evals.__main__; print(sorted({'openai', 'dotenv'} & set(sys.modules)))"

    assert run_python(["-c", probe], tmp_path, "0").strip() == "[]"


def write_session(folder: Path, coach_narrative: str = "The signal may have changed.") -> None:
    events = shift_and_peak()
    document = events.model_dump_json().encode()
    (folder / "events.json").write_bytes(document)
    for profile in PROFILES:
        story = a_story(events, profile, hashlib.sha256(document).hexdigest())
        if profile == "coach":
            story = rewritten(story, 1, "narrative", coach_narrative)
        (folder / f"story.{profile}.json").write_bytes(story.model_dump_json().encode())


def verdict(session: Path, profile: Profile) -> str:
    return EvalReport.model_validate_json(
        (session / f"eval_report.{profile}.json").read_bytes()
    ).verdict


@pytest.mark.parametrize(
    ("narrative", "status", "coach"),
    [("A shift of 3.5 may appear.", 0, "pass"), ("A shift of 9.9 may appear.", 1, "fail")],
)
def test_exit_code_tells_a_failed_verdict_from_a_failed_run(
    tmp_path: Path, narrative: str, status: int, coach: str
) -> None:
    write_session(tmp_path, narrative)

    assert main(["--session", str(tmp_path)]) == status
    assert (verdict(tmp_path, "researcher"), verdict(tmp_path, "coach")) == ("pass", coach)
    assert sorted(path.name for path in tmp_path.iterdir()) == sorted(
        ["events.json", *REPORTS, *STORIES]
    )
    for name in REPORTS:
        (tmp_path / name).unlink()

    assert main(["--session", str(tmp_path), "--profile", "researcher"]) == 0
    assert [path.name for path in tmp_path.glob("eval_report.*")] == ["eval_report.researcher.json"]


@pytest.mark.parametrize("leftover", ["copies of the previous reports", "staging folder"])
def test_a_folder_left_behind_does_not_fail_a_published_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, leftover: str
) -> None:
    write_session(tmp_path)
    for name in REPORTS:
        (tmp_path / name).write_bytes(b"previous report")
    remove: Callable[..., None] = shutil.rmtree

    def refuse_one(folder: str | Path, **options: object) -> None:
        holds_copies = Path(folder).name.startswith("previous-reports-")
        if holds_copies == (leftover == "copies of the previous reports"):
            raise PermissionError(f"{leftover} in use")
        remove(folder, **options)

    monkeypatch.setattr(shutil, "rmtree", refuse_one)
    monkeypatch.setattr(publication, "rmtree", refuse_one)

    with pytest.warns(UserWarning, match=f"could not remove .*{leftover} in use"):
        status = main(["--session", str(tmp_path)])

    assert status == 0
    assert (verdict(tmp_path, "researcher"), verdict(tmp_path, "coach")) == ("pass", "pass")


def missing_events(session: Path) -> None:
    (session / "events.json").unlink()


def invalid_events(session: Path) -> None:
    (session / "events.json").write_bytes(b'{"schema_version": 1}')


def inconsistent_events(session: Path) -> None:
    events = events_with([an_event(1, "workload_peak", "workload", [12, 13], 9.0)])
    (session / "events.json").write_bytes(events.model_dump_json().encode())


def missing_story(session: Path) -> None:
    (session / "story.researcher.json").unlink()


def invalid_story(session: Path) -> None:
    (session / "story.researcher.json").write_bytes(b"not json")


def mismatched_profile(session: Path) -> None:
    copy(session / "story.researcher.json", session / "story.coach.json")


def unreadable_second_story(session: Path) -> None:
    (session / "story.coach.json").unlink()
    (session / "story.coach.json").mkdir()


FAILURES: dict[str, Callable[[Path], None]] = {
    "missing events": missing_events,
    "invalid events": invalid_events,
    "inconsistent events": inconsistent_events,
    "missing story": missing_story,
    "invalid story": invalid_story,
    "mismatched profile": mismatched_profile,
    "unreadable second story": unreadable_second_story,
}


@pytest.mark.parametrize("failure", [*FAILURES, "failed rename"])
def test_failed_evaluation_keeps_the_previous_reports(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    failure: str,
) -> None:
    write_session(tmp_path)
    for name in REPORTS:
        (tmp_path / name).write_bytes(b"previous report")
    if failure == "failed rename":
        replace = Path.replace

        def refuse_coach(source: Path, target: Path) -> Path:
            if target.name == "eval_report.coach.json":
                raise PermissionError(f"cannot replace {target.name}")
            return replace(source, target)

        monkeypatch.setattr(Path, "replace", refuse_coach)
    else:
        FAILURES[failure](tmp_path)
    before = sorted(path.name for path in tmp_path.iterdir())

    status = main(["--session", str(tmp_path)])

    assert status == 2
    assert "evals:" in capsys.readouterr().err
    assert sorted(path.name for path in tmp_path.iterdir()) == before
    assert all((tmp_path / name).read_bytes() == b"previous report" for name in REPORTS)
