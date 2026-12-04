import re
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass, replace
from decimal import Decimal
from itertools import pairwise

from schemas import EvalReport, Events, ProseField, Story, Violation, ViolationKind
from storyteller.plan import PlannedChapter, plan_chapters
from storyteller.story import check_story

_HYPHENS = r"\-\u2010-\u2012"
_MINUS_SIGNS = "-\u2010\u2011\u2012\u2013\u2212"
_CARDINAL = (
    "(?:two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen"
    "|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety"
    "|hundreds?|thousands?|millions?|billions?|dozens?)"
)
_COMPOUND = rf"{_CARDINAL}(?:[{_HYPHENS}]?{_CARDINAL})*(?:[{_HYPHENS}]?fold)?"
_MAGNITUDE = "twice|doubl(?:e[sd]?|ing)|tripl(?:e[sd]?|ing)|half|halv(?:e[sd]?|ing)"
_JOIN = rf"[\s{_HYPHENS}\u2013]*"
_PERCENT_SIGNS = r"[%\u2030\u2031\ufe6a\uff05]"
_PERCENT_WORDS = r"(?:pct|per[\s-]?cent(?:ages?(?:[\s-]points?)?)?)(?![a-z])"
_PERCENTAGE = rf"{_JOIN}(?:{_PERCENT_SIGNS}|{_PERCENT_WORDS})"
_OTHER_UNIT = (
    rf"{_JOIN}(?:\u00d7|(?:hours?|hrs?|minutes?|mins?|milliseconds?|ms|k?hz|hertz|[u\u00b5\u03bc]v"
    r"|microvolts?|times)(?![a-z]))"
)
_FOLD = rf"[{_HYPHENS}\u2013]?fold\b"
_SECONDS = rf"(?:\s*|[{_HYPHENS}])(?:seconds?|secs?|s)\b"
_GLUED_LETTERS = r"(?=[^\W\d])\w+"
_TOKEN = re.compile(
    rf"(?P<event_id>evt-[0-9]+(?:\w+|[{_MINUS_SIGNS}/][0-9]+)*)"
    rf"|(?P<words>\b(?:{_COMPOUND}|{_MAGNITUDE})\b|[{_HYPHENS}]fold\b"
    rf"|\b{_PERCENT_WORDS}|{_PERCENT_SIGNS}|\u00d7)"
    rf"|(?P<prefix>[^\W\d]+[{_MINUS_SIGNS}]?)?"
    rf"(?P<sign>(?<![\w.])(?:\u2212\s*|[{_MINUS_SIGNS}+])|\b(?:minus|negative)\s+)?"
    r"(?P<digits>\d+(?:[.,]\d+)*|(?<![\w.])\.\d+)"
    rf"(?:(?P<refused>{_PERCENTAGE}|{_OTHER_UNIT}|{_FOLD})"
    rf"|(?P<seconds>{_SECONDS})"
    rf"|(?P<glued>{_GLUED_LETTERS}))?",
    re.IGNORECASE,
)
_RANGE_LINK = re.compile(rf"[{_HYPHENS}]?\s+(?:to|and)\s+|\s*[-\u2010-\u2014]\s*", re.IGNORECASE)
_PLAIN_NUMBER = re.compile(r"\d*\.?\d+")

Facts = Mapping[ViolationKind, frozenset[Decimal | str]]


@dataclass(frozen=True)
class _Mention:
    kind: ViolationKind
    key: Decimal | str
    found: re.Match[str]


def _mention(found: re.Match[str]) -> _Mention:
    text = found.group()
    if found["event_id"]:
        return _Mention("event_id", text.casefold(), found)
    digits = found["digits"]
    if (
        found["words"]
        or found["prefix"]
        or found["refused"]
        or found["glued"]
        or not _PLAIN_NUMBER.fullmatch(digits)
    ):
        return _Mention("unsupported_expression", text, found)
    sign = "" if found["sign"] in (None, "+") else "-"
    return _Mention("timestamp" if found["seconds"] else "value", Decimal(sign + digits), found)


def _opens_a_range(first: _Mention, second: _Mention) -> bool:
    between = first.found.string[first.found.end() : second.found.start()]
    return (
        first.kind == "value"
        and second.kind == "timestamp"
        and _RANGE_LINK.fullmatch(between) is not None
    )


def _read(text: str) -> list[_Mention]:
    mentions = [_mention(found) for found in _TOKEN.finditer(text)]
    for index, (first, second) in enumerate(pairwise(list(mentions))):
        if _opens_a_range(first, second):
            mentions[index] = replace(first, kind="timestamp")
    return mentions


def _decimals(*numbers: float) -> frozenset[Decimal | str]:
    return frozenset(Decimal(str(number)) for number in numbers)


def _facts(events: Events, planned: PlannedChapter | None) -> Facts:
    session, detection, quality = events.session, events.detection, events.quality
    times = _decimals(0, session.boundary_s, session.duration_s, session.window_s, session.step_s)
    values = _decimals(
        detection.z_threshold,
        detection.min_consecutive_windows,
        detection.transition_windows,
        quality.clean_rest_windows,
        quality.rest_windows,
        quality.clean_task_windows,
        quality.task_windows,
        quality.flagged_windows,
    )
    event_ids: frozenset[Decimal | str] = frozenset()
    if planned is not None:
        times |= _decimals(planned.start_s, planned.end_s)
        for event, evidence in zip(planned.events, planned.evidence, strict=True):
            times |= _decimals(event.start_s, event.end_s, evidence.timestamp_s)
            values |= _decimals(evidence.metric_value, event.threshold_used)
            event_ids |= {event.event_id}
    return {"timestamp": times, "value": values, "event_id": event_ids}


def _broken_rules(story: Story, events: Events, events_sha256: str) -> list[Violation]:
    try:
        check_story(story, events, events_sha256)
    except ValueError as error:
        return [Violation(kind="story_contract", chapter_id=None, field=None, detail=str(error))]
    return []


def evaluate(story: Story, events: Events, story_sha256: str, events_sha256: str) -> EvalReport:
    planned = {chapter.chapter_id: chapter for chapter in plan_chapters(events)}
    violations = _broken_rules(story, events, events_sha256)
    read: Counter[ViolationKind] = Counter()
    for chapter in story.chapters:
        facts = _facts(events, planned.get(chapter.chapter_id))
        prose: tuple[tuple[ProseField, str], ...] = (
            ("title", chapter.title),
            ("narrative", chapter.narrative),
        )
        for field, text in prose:
            for mention in _read(text):
                read[mention.kind] += 1
                if mention.key not in facts.get(mention.kind, frozenset()):
                    violations.append(
                        Violation(
                            kind=mention.kind,
                            chapter_id=chapter.chapter_id,
                            field=field,
                            detail=mention.found.group(),
                        )
                    )
    return EvalReport.model_validate(
        {
            "schema_version": 1,
            "session_id": events.session.subject_id,
            "profile": story.profile,
            "quality_status": events.quality.status,
            "verdict": "fail" if violations else "pass",
            "inputs": {"events_sha256": events_sha256, "story_sha256": story_sha256},
            "checked": {
                "values": read["value"],
                "timestamps": read["timestamp"],
                "event_ids": read["event_id"],
                "evidence_refs": sum(len(chapter.evidence_refs) for chapter in story.chapters),
            },
            "violations": violations,
        }
    )
