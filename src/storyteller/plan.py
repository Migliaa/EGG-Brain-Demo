from collections.abc import Sequence
from dataclasses import dataclass
from operator import attrgetter

from schemas import SEGMENT_S, SESSION_S, Event, Events, EvidenceRef, Notice


@dataclass(frozen=True)
class PlannedChapter:
    chapter_id: str
    start_s: int
    end_s: int
    events: tuple[Event, ...]
    evidence: tuple[EvidenceRef, ...]


def _timestamp(event: Event, events: Events) -> int:
    if event.type == "state_transition":
        after = events.detection.transition_windows
        if not 0 < after < len(event.window_indices):
            raise ValueError(f"{event.event_id}: no evidence window on each side of the boundary")
        return events.windows[event.window_indices[-after]].start_s
    for index in event.window_indices:
        if events.windows[index].session_z(event.metric) == event.peak_value:
            return events.windows[index].start_s
    raise ValueError(f"{event.event_id}: no evidence window holds its peak value")


def _evidence(event: Event, events: Events) -> EvidenceRef:
    return EvidenceRef(
        event_id=event.event_id,
        timestamp_s=_timestamp(event, events),
        metric_value=event.peak_value,
        value_kind="mean_z_shift" if event.type == "state_transition" else "extreme_z",
    )


def _episodes(found: Sequence[Event]) -> list[list[Event]]:
    episodes: list[list[Event]] = []
    running_end = 0
    for event in sorted(found, key=attrgetter("start_s")):
        if episodes and event.start_s < running_end:
            episodes[-1].append(event)
        else:
            episodes.append([event])
        running_end = max(running_end, event.end_s)
    return episodes


def plan_chapters(events: Events) -> list[PlannedChapter]:
    spans: list[tuple[int, int, list[Event]]] = [
        (episode[0].start_s, max(event.end_s for event in episode), episode)
        for episode in _episodes(events.events)
    ]
    if not spans:
        spans = [(0, SEGMENT_S, []), (SEGMENT_S, SESSION_S, [])]
    elif (opening_end := min(SEGMENT_S, spans[0][0])) > 0:
        spans.insert(0, (0, opening_end, []))
    return [
        PlannedChapter(
            chapter_id=f"ch-{number:02d}",
            start_s=start_s,
            end_s=end_s,
            events=tuple(episode),
            evidence=tuple(_evidence(event, events) for event in episode),
        )
        for number, (start_s, end_s, episode) in enumerate(spans, start=1)
    ]


def notices(events: Events) -> list[Notice]:
    found = [
        Notice(
            kind="spliced_session",
            text=(
                "This session joins a rest recording and a mental arithmetic recording of the "
                f"same subject: the change at {SEGMENT_S} s is not continuous in time."
            ),
        ),
        Notice(
            kind="non_clinical",
            text=(
                "This is a demonstration on public research data. It is not a medical "
                "assessment and offers no health advice."
            ),
        ),
    ]
    quality = events.quality
    if quality.status != "ok":
        limit = (
            "No events could be assessed, because the rest baseline is insufficient"
            if quality.status == "insufficient_baseline"
            else "Reliability is limited and every statement calls for caution"
        )
        found.append(
            Notice(
                kind="data_quality",
                text=(
                    f"{limit}: {quality.clean_rest_windows} of {quality.rest_windows} rest "
                    f"windows and {quality.clean_task_windows} of {quality.task_windows} task "
                    "windows are free of artifacts."
                ),
            )
        )
    return found
