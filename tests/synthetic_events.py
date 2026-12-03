import json
from collections.abc import Collection, Mapping, Sequence

from event_detector.report import build_events
from schemas import Events, StoryDraft
from storyteller.model import ModelReply, StoryRequest
from synthetic_metrics import build_metrics

EventData = dict[str, object]


def an_event(
    number: int,
    event_type: str,
    metric: str,
    indices: Sequence[int],
    value: float,
    threshold: float = 2.0,
) -> EventData:
    return {
        "event_id": f"evt-{number:03d}",
        "type": event_type,
        "metric": metric,
        "start_s": indices[0] * 5,
        "end_s": indices[-1] * 5 + 10,
        "window_indices": list(indices),
        "peak_value": value,
        "threshold_used": threshold,
        "primary_region": "parietal",
        "confidence": "high",
    }


def events_with(
    events: Sequence[EventData] = (),
    scores: Mapping[tuple[int, str], float] | None = None,
    flagged: Collection[int] = (),
    status: str = "ok",
) -> Events:
    document = build_events(build_metrics(), "0" * 64).model_dump(mode="json")
    for (index, metric), z in (scores or {}).items():
        document["windows"][index][f"{metric}_z"] = z
    for index in flagged:
        window = document["windows"][index]
        window.update(artifact_flag=True, workload_z=None, engagement_z=None)
        for region in window["regions"].values():
            region.update(dict.fromkeys(region))
    document["quality"]["status"] = status
    document["events"] = list(events)
    return Events.model_validate(document)


def shift_and_peak() -> Events:
    return events_with(
        [
            an_event(1, "state_transition", "workload", [9, 10, 12, 13], 3.5),
            an_event(2, "workload_peak", "workload", [12, 13, 14], 5.25),
        ],
        scores={(12, "workload"): 3.0, (13, "workload"): 5.25, (14, "workload"): 5.25},
    )


def chapter_ids(request: StoryRequest) -> list[str]:
    return [chapter["chapter_id"] for chapter in json.loads(request.brief)["chapters"]]


class StubModel:
    def __init__(self, narrative: str = "The signal may have changed.") -> None:
        self.narrative = narrative
        self.requests: list[StoryRequest] = []

    def draft(self, request: StoryRequest) -> ModelReply:
        self.requests.append(request)
        chapters = [
            {
                "chapter_id": chapter_id,
                "title": f"Reading {len(self.requests)}",
                "narrative": self.narrative,
            }
            for chapter_id in chapter_ids(request)
        ]
        return ModelReply(StoryDraft.model_validate({"chapters": chapters}), "served-model-1")
