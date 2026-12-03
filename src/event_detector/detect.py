import statistics
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from itertools import groupby
from operator import attrgetter

from event_detector.baseline import region_logs
from schemas import (
    REGIONS,
    BaselineStats,
    Confidence,
    Event,
    EventMetric,
    EventType,
    Metrics,
    RegionName,
    SessionQuality,
    WindowScores,
)

Z_THRESHOLD = 2.0
MIN_CONSECUTIVE_WINDOWS = 2
TRANSITION_WINDOWS = 2
STRONG_VALUE = 3.0
STRONG_RUN_WINDOWS = 3
METRICS: tuple[EventMetric, ...] = ("workload", "engagement")


@dataclass(frozen=True)
class Finding:
    type: EventType
    metric: EventMetric
    start_s: int
    end_s: int
    window_indices: list[int]
    peak_value: float
    threshold_used: float
    primary_region: RegionName
    is_strong: bool


@dataclass(frozen=True)
class Evidence:
    metrics: Metrics
    baseline: BaselineStats
    scores: Sequence[WindowScores]

    def log_change(self, region: RegionName, name: str, indices: Sequence[int]) -> float:
        mean = getattr(self.baseline.regions[region], name).mean
        change = statistics.fmean(
            region_logs(self.metrics.windows[index], region)[name] - mean for index in indices
        )
        return round(change, 3)

    def primary_region(
        self, metric: EventMetric, direction: float, indices: Sequence[int]
    ) -> RegionName:
        moves: dict[RegionName, float]
        if metric == "workload":
            moves = {
                "frontal": direction * self.log_change("frontal", "theta", indices),
                "parietal": -direction * self.log_change("parietal", "alpha", indices),
            }
        else:
            moves = {
                region: direction * self.log_change(region, "engagement", indices)
                for region in REGIONS
            }
        return max(moves, key=moves.__getitem__)


def _runs(
    items: Sequence[WindowScores], keep: Callable[[WindowScores], bool]
) -> list[list[WindowScores]]:
    return [list(group) for kept, group in groupby(items, key=keep) if kept]


def _excursions(
    evidence: Evidence, event_type: EventType, metric: EventMetric, direction: float
) -> list[Finding]:
    def beyond(window: WindowScores) -> bool:
        z = window.session_z(metric)
        return z is not None and direction * z >= Z_THRESHOLD

    findings = []
    for run in _runs(evidence.scores, beyond):
        if len(run) < MIN_CONSECUTIVE_WINDOWS:
            continue
        scored = [(w.index, z) for w in run if (z := w.session_z(metric)) is not None]
        peak_index, peak = max(scored, key=lambda pair: direction * pair[1])
        findings.append(
            Finding(
                type=event_type,
                metric=metric,
                start_s=run[0].start_s,
                end_s=run[-1].end_s,
                window_indices=[w.index for w in run],
                peak_value=peak,
                threshold_used=direction * Z_THRESHOLD,
                primary_region=evidence.primary_region(metric, direction, [peak_index]),
                is_strong=len(run) >= STRONG_RUN_WINDOWS and abs(peak) >= STRONG_VALUE,
            )
        )
    return findings


def _departure(pair: Sequence[float]) -> float | None:
    for direction in (1.0, -1.0):
        if all(direction * z >= Z_THRESHOLD for z in pair):
            return direction
    return None


def _within(pair: Sequence[float]) -> bool:
    return all(abs(z) < Z_THRESHOLD for z in pair)


def _transition_at(evidence: Evidence, metric: EventMetric, first_after: int) -> Finding | None:
    boundary_s = evidence.scores[first_after].start_s
    before = [w for w in evidence.scores if w.end_s <= boundary_s][-TRANSITION_WINDOWS:]
    after = list(evidence.scores[first_after : first_after + TRANSITION_WINDOWS])
    if len(before) < TRANSITION_WINDOWS or len(after) < TRANSITION_WINDOWS:
        return None
    z_before = [z for w in before if (z := w.session_z(metric)) is not None]
    z_after = [z for w in after if (z := w.session_z(metric)) is not None]
    if len(z_before) < TRANSITION_WINDOWS or len(z_after) < TRANSITION_WINDOWS:
        return None
    if _within(z_before) and (direction := _departure(z_after)) is not None:
        beyond = after
    elif _within(z_after) and (direction := _departure(z_before)) is not None:
        beyond = before
    else:
        return None
    shift = round(statistics.fmean(z_after) - statistics.fmean(z_before), 3)
    return Finding(
        type="state_transition",
        metric=metric,
        start_s=before[0].start_s,
        end_s=after[-1].end_s,
        window_indices=[w.index for w in before + after],
        peak_value=shift,
        threshold_used=direction * Z_THRESHOLD,
        primary_region=evidence.primary_region(metric, direction, [w.index for w in beyond]),
        is_strong=abs(shift) >= STRONG_VALUE,
    )


def _transitions(evidence: Evidence, metric: EventMetric) -> list[Finding]:
    candidates = [
        _transition_at(evidence, metric, first_after) for first_after in range(len(evidence.scores))
    ]

    def rising(candidate: Finding | None) -> bool | None:
        return None if candidate is None else candidate.peak_value > 0

    return [
        max((c for c in group if c is not None), key=lambda c: abs(c.peak_value))
        for direction, group in groupby(candidates, key=rising)
        if direction is not None
    ]


def _confidence(finding: Finding, quality: SessionQuality) -> Confidence:
    if quality.status == "low_quality":
        return "low"
    return "high" if finding.is_strong else "medium"


def detect(
    metrics: Metrics,
    baseline: BaselineStats,
    scores: Sequence[WindowScores],
    quality: SessionQuality,
) -> list[Event]:
    if quality.status == "insufficient_baseline":
        return []
    evidence = Evidence(metrics, baseline, scores)
    findings = _excursions(evidence, "workload_peak", "workload", 1.0)
    findings += _excursions(evidence, "engagement_drop", "engagement", -1.0)
    for metric in METRICS:
        findings += _transitions(evidence, metric)
    findings.sort(key=attrgetter("start_s", "type", "metric"))
    return [
        Event(
            event_id=f"evt-{number:03d}",
            type=f.type,
            metric=f.metric,
            start_s=f.start_s,
            end_s=f.end_s,
            window_indices=f.window_indices,
            peak_value=f.peak_value,
            threshold_used=f.threshold_used,
            primary_region=f.primary_region,
            confidence=_confidence(f, quality),
        )
        for number, f in enumerate(findings, start=1)
    ]
