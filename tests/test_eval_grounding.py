from collections.abc import Callable

import pytest

from evals.grounding import evaluate
from schemas import EvalReport, Events, Story
from synthetic_events import an_event, events_with, shift_and_peak
from synthetic_stories import EVENTS_SHA, Document, a_story, rewritten

STORY_SHA = "b" * 64
OPENING, EPISODE = 0, 1

Found = tuple[str, str | None, str | None, str]


def judge(story: Story, events: Events | None = None) -> EvalReport:
    return evaluate(story, events or shift_and_peak(), STORY_SHA, EVENTS_SHA)


def told(chapter: int, text: str, field: str = "narrative") -> EvalReport:
    return judge(rewritten(a_story(), chapter, field, text))


def found(report: EvalReport) -> list[Found]:
    return [(v.kind, v.chapter_id, v.field, v.detail) for v in report.violations]


def drop_events() -> Events:
    return events_with(
        [an_event(1, "engagement_drop", "engagement", [18, 19, 20], -4.5, -2.0)],
        scores={(18, "engagement"): -2.5, (19, "engagement"): -3.0, (20, "engagement"): -4.5},
    )


def test_anchored_story_passes_the_gate() -> None:
    story = rewritten(
        a_story(),
        OPENING,
        "narrative",
        "From 0 to 45 s no sustained change met the rule of 2 windows.",
    )
    story = rewritten(story, EPISODE, "title", "A reading at 65 s in evt-002")
    story = rewritten(
        story,
        EPISODE,
        "narrative",
        "Between 45 and 80 seconds the shift EVT-001 of 3.5 and a peak of 5.25 may have passed "
        "the threshold of 2.0, with 11 clean task windows.",
    )

    report = judge(story)

    assert (report.verdict, report.violations) == ("pass", [])
    assert report.checked.model_dump() == {
        "values": 5,
        "timestamps": 5,
        "event_ids": 2,
        "evidence_refs": 2,
    }
    assert (report.session_id, report.profile, report.quality_status) == (
        "Subject99",
        "researcher",
        "ok",
    )
    assert report.inputs.model_dump() == {
        "events_sha256": EVENTS_SHA,
        "story_sha256": STORY_SHA,
    }


NOTATIONS = {
    "a whole number for a decimal": ("A threshold of 2 may apply.", 1, 0),
    "trailing zeros": ("Readings of 5.250 and 3.50 may appear.", 2, 0),
    "a plus sign": ("A shift of +3.5 may appear.", 1, 0),
    "a range with to": ("From 45 to 80 s it may rise.", 0, 2),
    "a range with and": ("Between 45 and 80 seconds it may rise.", 0, 2),
    "a range with an en dash": ("It may rise at 45–80 s.", 0, 2),
    "a range with a hyphen": ("It may rise at 45-80 sec.", 0, 2),
    "a range with a spaced dash": ("It may rise at 45 — 80 secs.", 0, 2),
    "a unit on both ends": ("From 45 s to 80 s it may rise.", 0, 2),
    "a hyphenated unit": ("A 60-second rest may precede it.", 0, 1),
    "a non-breaking hyphen": ("A 60‑second rest may precede it.", 0, 1),
    "a unit without a space": ("It may start at 60s.", 0, 1),
    "the singular unit": ("Each 10 second window may count.", 0, 1),
    "a suspended hyphen": ("During the 60- to 75-second span it may rise.", 0, 2),
    "a word after an event id": ("The evt-001-based reading may hold.", 0, 0),
    "a value beside a time": ("It may reach 5.25 at 65 s.", 1, 1),
    "a value before a range word": ("It may reach 5.25 and last until 80 s.", 1, 1),
    "words that only look refused": (
        "One reading of the second window often unfolds at times.",
        0,
        0,
    ),
}


@pytest.mark.parametrize("notation", NOTATIONS)
def test_supported_notations_pass_the_gate(notation: str) -> None:
    text, values, timestamps = NOTATIONS[notation]

    report = told(EPISODE, text)

    assert found(report) == []
    assert (report.checked.values, report.checked.timestamps) == (values, timestamps)


@pytest.mark.parametrize("minus", ["-", "−", "–", "− ", "minus ", "Negative "])
def test_a_negative_value_passes_with_any_minus_sign(minus: str) -> None:
    events = drop_events()
    story = rewritten(
        a_story(events), 1, "narrative", f"A fall to {minus}4.5, past {minus}2, may appear."
    )

    report = judge(story, events)

    assert found(report) == []
    assert report.checked.values == 2


def test_a_sign_dropped_from_a_negative_value_fails_the_gate() -> None:
    events = drop_events()
    story = rewritten(a_story(events), 1, "narrative", "A fall of 4.5 may appear.")

    assert found(judge(story, events)) == [("value", "ch-02", "narrative", "4.5")]


UNSUPPORTED_VALUES = {
    "invented": (EPISODE, "A reading of 7.1 may appear.", "7.1"),
    "rounded down": (EPISODE, "A reading of 5.2 may appear.", "5.2"),
    "rounded up": (EPISODE, "A reading of 5.3 may appear.", "5.3"),
    "sign flipped": (EPISODE, "A shift of -3.5 may appear.", "-3.5"),
    "sign flipped, typographic": (EPISODE, "A shift of −5.25 may appear.", "−5.25"),
    "sign flipped, en dash": (EPISODE, "A shift of –5.25 may appear.", "–5.25"),
    "sign flipped, spaced minus": (EPISODE, "A shift of − 3.5 may appear.", "− 3.5"),
    "sign flipped in words": (EPISODE, "A shift of minus 3.5 may appear.", "minus 3.5"),
    "sign flipped as negative": (EPISODE, "A Negative 5.25 may appear.", "Negative 5.25"),
    "leading dot": (EPISODE, "A reading of .2 may appear.", ".2"),
    "sign flipped, non-breaking hyphen": (EPISODE, "A shift of ‑3.5 may appear.", "‑3.5"),
    "of another chapter": (OPENING, "A reading of 5.25 may appear.", "5.25"),
    "a time written as a value": (EPISODE, "A reading of 65 may appear.", "65"),
}


@pytest.mark.parametrize("field", ["title", "narrative"])
@pytest.mark.parametrize("case", UNSUPPORTED_VALUES)
def test_unsupported_value_fails_the_gate(case: str, field: str) -> None:
    chapter, text, detail = UNSUPPORTED_VALUES[case]

    report = told(chapter, text, field)

    assert report.verdict == "fail"
    assert found(report) == [("value", f"ch-0{chapter + 1}", field, detail)]


UNSUPPORTED_TIMES = {
    "of another chapter": (OPENING, "It may start at 65 s.", "65 s"),
    "of no chapter": (EPISODE, "It may start at 33 seconds.", "33 seconds"),
    "start of a range": (EPISODE, "From 33 to 80 s it may rise.", "33"),
    "end of a range": (EPISODE, "From 45 to 99 s it may rise.", "99 s"),
    "start of a dashed range": (EPISODE, "It may rise at 33–80 s.", "33"),
    "end of a dashed range": (EPISODE, "It may rise at 45-99 s.", "99 s"),
    "a value written as a time": (EPISODE, "It may last 3.5 s.", "3.5 s"),
    "a negative time": (EPISODE, "It may start at -45 s.", "-45 s"),
}


@pytest.mark.parametrize("case", UNSUPPORTED_TIMES)
def test_unsupported_timestamp_fails_the_gate(case: str) -> None:
    chapter, text, detail = UNSUPPORTED_TIMES[case]

    report = told(chapter, text)

    assert report.verdict == "fail"
    assert found(report) == [("timestamp", f"ch-0{chapter + 1}", "narrative", detail)]


FOREIGN_IDS = {
    "unknown": (EPISODE, "narrative", "evt-009"),
    "unknown in capitals": (EPISODE, "title", "EVT-7"),
    "of another chapter": (OPENING, "narrative", "evt-001"),
    "of another chapter in mixed case": (OPENING, "title", "Evt-002"),
}


@pytest.mark.parametrize("case", FOREIGN_IDS)
def test_foreign_event_id_fails_the_gate(case: str) -> None:
    chapter, field, event_id = FOREIGN_IDS[case]

    report = told(chapter, f"As {event_id} may show.", field)

    assert report.verdict == "fail"
    assert [v.kind for v in report.violations] == ["story_contract", "event_id"]
    assert found(report)[1] == ("event_id", f"ch-0{chapter + 1}", field, event_id)
    assert (report.checked.event_ids, report.checked.values) == (1, 0)


REFUSED = {
    "5.25%": "5.25%",
    "2 percent": "2 percent",
    "2 per cent": "2 per cent",
    "2 minutes": "2 minutes",
    "2 hours": "2 hours",
    "a 2-minute rest": "2-minute",
    "2 ms": "2 ms",
    "2Hz": "2Hz",
    "2 µV": "2 µV",
    "2 μV": "2 μV",
    "2 times": "2 times",
    "2× the rest": "2×",
    "two windows": "two",
    "Eleven windows": "Eleven",
    "twenty readings": "twenty",
    "a hundred readings": "hundred",
    "twice the rest": "twice",
    "it doubled": "doubled",
    "a triple rise": "triple",
    "half the rest": "half",
    "it halved": "halved",
    "a 2-fold rise": "2-fold",
    "a 2‑fold rise": "2‑fold",
    "a 2–fold rise": "2–fold",
    "a 2‑minute rest": "2‑minute",
    "2 pct": "2 pct",
    "3.5 ％": "3.5 ％",
    "a threefold rise": "threefold",
    "channel Fp1": "Fp1",
    "channel T4": "T4",
    "chapter ch-02": "ch-02",
    "the 2nd reading": "2nd",
    "a score of 4,11": "4,11",
}


@pytest.mark.parametrize("phrase", REFUSED)
def test_unsupported_expression_fails_the_gate(phrase: str) -> None:
    report = told(EPISODE, f"It may show {phrase} here.")

    assert report.verdict == "fail"
    assert found(report) == [("unsupported_expression", "ch-02", "narrative", REFUSED[phrase])]
    assert (report.checked.values, report.checked.timestamps) == (0, 0)


APART_FROM_THE_NUMBER = {
    "a percentage change of 3.5": "percentage",
    "Percentages near 3.5": "Percentages",
    "3.5 (%)": "%",
    "3.5 **percent**": "percent",
    "one per cent": "per cent",
    "×2 the rest": "×",
    "× 2 the rest": "×",
}


@pytest.mark.parametrize("phrase", APART_FROM_THE_NUMBER)
def test_a_percentage_or_multiplier_apart_from_its_number_fails_the_gate(phrase: str) -> None:
    report = told(EPISODE, f"It may show {phrase} here.")

    expected = ("unsupported_expression", "ch-02", "narrative", APART_FROM_THE_NUMBER[phrase])
    assert found(report) == [expected]


@pytest.mark.parametrize("token", ["evt-002b", "evt-002–003", "evt-002/003", "evt-001_9"])
def test_an_event_id_with_a_tail_fails_the_gate(token: str) -> None:
    report = told(EPISODE, f"As {token} may show.")

    assert found(report) == [("event_id", "ch-02", "narrative", token)]
    assert report.checked.values == 0


def test_a_refused_expression_stays_refused_at_the_start_of_a_range() -> None:
    report = told(EPISODE, "It may last from 2% to 80 s.")

    assert found(report) == [("unsupported_expression", "ch-02", "narrative", "2%")]


def distinct_facts() -> Events:
    document = shift_and_peak().model_dump(mode="json")
    document["detection"].update(
        z_threshold=2.5,
        min_consecutive_windows=6,
        transition_windows=3,
        min_baseline_windows=31,
        min_clean_windows=32,
    )
    document["quality"].update(
        clean_rest_windows=21,
        rest_windows=22,
        clean_task_windows=23,
        task_windows=24,
        flagged_windows=25,
    )
    return Events.model_validate(document)


def test_the_session_facts_are_supported_in_every_chapter() -> None:
    events = distinct_facts()
    story = rewritten(
        a_story(events),
        OPENING,
        "narrative",
        "At 0 s, 5 s, 10 s, 60 s and 120 s: 2.5, 6, 3, 21, 22, 23, 24 or 25 may appear.",
    )

    report = judge(story, events)

    assert found(report) == []
    assert (report.checked.values, report.checked.timestamps) == (8, 5)


@pytest.mark.parametrize("unsent", ["31", "32"])
def test_a_detection_setting_outside_the_facts_fails_the_gate(unsent: str) -> None:
    events = distinct_facts()
    story = rewritten(a_story(events), OPENING, "narrative", f"A minimum of {unsent} may apply.")

    assert found(judge(story, events)) == [("value", "ch-01", "narrative", unsent)]


def other_source_hash(story: Document) -> None:
    story["generation"]["events_sha256"] = "c" * 64


def altered_evidence(story: Document) -> None:
    story["chapters"][1]["evidence_refs"][0]["metric_value"] = 9.9


def altered_notice(story: Document) -> None:
    story["notices"][1]["text"] = "Trust this reading."


def altered_interval(story: Document) -> None:
    story["chapters"][1]["end_s"] = 90


def clinical_term(story: Document) -> None:
    story["chapters"][0]["narrative"] = "No diagnosis is offered."


BROKEN_RULES: dict[str, tuple[Callable[[Document], None], str]] = {
    "source hash": (other_source_hash, "another events.json"),
    "evidence": (altered_evidence, "evidence differ"),
    "notice": (altered_notice, "notices differ"),
    "chapter interval": (altered_interval, "chapters or their evidence differ"),
    "clinical term": (clinical_term, "ch-01: uses clinical terms: diagnos"),
}


def altered(change: Callable[[Document], None]) -> Story:
    document = a_story().model_dump(mode="json")
    change(document)
    return Story.model_validate(document)


@pytest.mark.parametrize("rule", BROKEN_RULES)
def test_broken_story_rule_fails_the_gate(rule: str) -> None:
    change, reason = BROKEN_RULES[rule]

    report = judge(altered(change))

    assert report.verdict == "fail"
    (violation,) = report.violations
    assert (violation.kind, violation.chapter_id, violation.field) == ("story_contract", None, None)
    assert reason in violation.detail


def stretched(story: Document) -> None:
    story["chapters"][1].update(end_s=100, narrative="It may last until 100 s.")


def with_foreign_evidence(story: Document) -> None:
    altered_evidence(story)
    story["chapters"][1]["narrative"] = "A shift of 9.9 may appear."


def unplanned(story: Document) -> None:
    story["chapters"].append(
        {
            "chapter_id": "ch-03",
            "title": "After 80 s",
            "narrative": "At 60 s a threshold of 2.0 may meet 5.25 until 45 s.",
            "start_s": 80,
            "end_s": 120,
            "evidence_refs": [],
        }
    )


WIDENINGS: dict[str, tuple[Callable[[Document], None], list[Found]]] = {
    "stretched": (stretched, [("timestamp", "ch-02", "narrative", "100 s")]),
    "foreign evidence": (with_foreign_evidence, [("value", "ch-02", "narrative", "9.9")]),
    "unplanned": (
        unplanned,
        [
            ("timestamp", "ch-03", "title", "80 s"),
            ("value", "ch-03", "narrative", "5.25"),
            ("timestamp", "ch-03", "narrative", "45 s"),
        ],
    ),
}


@pytest.mark.parametrize("widening", WIDENINGS)
def test_altered_chapter_cannot_widen_its_own_facts(widening: str) -> None:
    change, expected = WIDENINGS[widening]

    report = judge(altered(change))

    assert [v.kind for v in report.violations][0] == "story_contract"
    assert found(report)[1:] == expected
