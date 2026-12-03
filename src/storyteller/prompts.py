import json
from collections.abc import Sequence

from schemas import SEGMENT_S, SESSION_S, Event, Events, EvidenceRef, Profile
from storyteller.model import StoryRequest
from storyteller.plan import PlannedChapter, plan_chapters
from storyteller.rules import CLINICAL_STEMS, NARRATIVE_LIMIT, TITLE_LIMIT

PROMPT_VERSION = "3"

SHARED_RULES = f"""\
You write the chapters of a short story about one EEG session. The user message is a brief in JSON,
prepared by deterministic code: it is your only source. The session shows a rest segment followed by
a mental arithmetic segment, taken from two separate recordings of the same subject.

How to read the brief:
- workload is frontal theta power divided by parietal alpha power; engagement is beta power divided
  by the sum of alpha and theta power.
- Z-scores measure the distance from this subject's own rest baseline.
- An event needs consecutive clean windows beyond the threshold, as stated in detection_rule. Only
  rises of workload form a workload_peak and only falls of engagement form an engagement_drop.
- A state_transition is a change between the two sides of a boundary. The sign of metric_value
  gives its direction; the sign of threshold_used names the threshold that one side crossed.
- value_kind extreme_z is the most extreme Z-score inside a peak or a drop. value_kind mean_z_shift
  is a difference of mean Z-scores across a boundary: no moment of the session reached it, and it is
  not comparable with an extreme_z.
- An event with part_of describes the same phenomenon as the event it names: tell them once.

Rules for every chapter:
- Return exactly the planned chapters, with the same chapter_id, in the same order, each with a
  title of at most {TITLE_LIMIT} characters and a narrative of at most {NARRATIVE_LIMIT} characters.
- Write in English. Whatever the reader, word every statement about what the signal did as
  probable, with may, suggests, appears or is consistent with: never say flatly that a measure rose
  or fell. Only what the detection rule accepted or rejected can be stated as a fact.
- Write only numbers that appear verbatim in the brief. Never compute, round, convert or count.
- primary_region is where the larger change of the metric was seen, never the source or the place of
  a mental activity.
- Claim nothing about times, events or measures outside the chapter, and name an event_id only in
  the chapter that holds that event.
- In a chapter without events, say that no sustained change met the detection rule. Invent no peak,
  drop or trend, and do not call the signal flat, stable or unchanged.
- If holds_crossings_without_event is true, some windows beyond the threshold formed no event,
  because too few of them were consecutive or because they moved in a direction the rule does not
  detect: do not call them brief, do not present them as events and do not deny them.
- If holds_flagged_windows is true, part of the signal was excluded because of artifacts: claim no
  continuity across it.
- If quality status is low_quality, state that the evidence is limited and do not link separate
  events into a continuous course. If it is insufficient_baseline, say that changes could not be
  assessed, instead of saying that none was found.
- Never offer a diagnosis, a judgement about health or abilities, or advice. Never write a word
  containing any of these, not even to deny it: {", ".join(CLINICAL_STEMS)}. The reader gets the
  disclaimers separately."""

REGISTERS: dict[Profile, str] = {
    "researcher": (
        "Reader: a researcher. Name the metrics, give Z-scores and values together with their "
        "kind, regions, confidence and the limits of the evidence."
    ),
    "coach": (
        "Reader: a coach with no technical background. Use plain everyday language with no "
        "statistical jargon, band names or event identifiers. Say in which direction something "
        "moved, when, and how strongly. Give no health advice."
    ),
}


def _same_phenomenon(shift: Event, other: Event) -> bool:
    return (
        other.type != "state_transition"
        and other.metric == shift.metric
        and (other.threshold_used > 0) == (shift.threshold_used > 0)
        and bool(set(other.window_indices) & set(shift.window_indices))
    )


def _event_brief(
    event: Event, evidence: EvidenceRef, neighbours: Sequence[Event]
) -> dict[str, object]:
    brief: dict[str, object] = {
        "event_id": event.event_id,
        "type": event.type,
        "metric": event.metric,
        "start_s": event.start_s,
        "end_s": event.end_s,
        "timestamp_s": evidence.timestamp_s,
        "metric_value": evidence.metric_value,
        "value_kind": evidence.value_kind,
        "threshold_used": event.threshold_used,
        "primary_region": event.primary_region,
        "confidence": event.confidence,
    }
    if event.type == "state_transition":
        whole = next((o.event_id for o in neighbours if _same_phenomenon(event, o)), None)
        if whole is not None:
            brief["part_of"] = whole
    return brief


def _crossed_without_event(events: Events, chapter: PlannedChapter) -> bool:
    threshold = events.detection.z_threshold
    for metric in ("workload", "engagement"):
        cited = {
            i for event in events.events if event.metric == metric for i in event.window_indices
        }
        for window in events.windows:
            z = window.session_z(metric)
            inside = window.start_s < chapter.end_s and window.end_s > chapter.start_s
            if inside and window.index not in cited and z is not None and abs(z) >= threshold:
                return True
    return False


def _chapter_brief(events: Events, chapter: PlannedChapter) -> dict[str, object]:
    return {
        "chapter_id": chapter.chapter_id,
        "start_s": chapter.start_s,
        "end_s": chapter.end_s,
        "holds_flagged_windows": any(
            w.artifact_flag and w.start_s < chapter.end_s and w.end_s > chapter.start_s
            for w in events.windows
        ),
        "holds_crossings_without_event": _crossed_without_event(events, chapter),
        "events": [
            _event_brief(event, evidence, chapter.events)
            for event, evidence in zip(chapter.events, chapter.evidence, strict=True)
        ],
    }


def build_request(events: Events, profile: Profile) -> StoryRequest:
    detection = events.detection
    brief = {
        "session": {
            "duration_s": SESSION_S,
            "segments": [
                {"condition": "rest", "start_s": 0, "end_s": SEGMENT_S},
                {"condition": "mental arithmetic", "start_s": SEGMENT_S, "end_s": SESSION_S},
            ],
        },
        "quality": events.quality.model_dump(),
        "detection_rule": {
            "z_threshold": detection.z_threshold,
            "min_consecutive_windows": detection.min_consecutive_windows,
            "transition_windows": detection.transition_windows,
            "window_s": events.session.window_s,
            "step_s": events.session.step_s,
        },
        "chapters": [_chapter_brief(events, chapter) for chapter in plan_chapters(events)],
    }
    return StoryRequest(
        system=f"{SHARED_RULES}\n\n{REGISTERS[profile]}", brief=json.dumps(brief, indent=1)
    )
