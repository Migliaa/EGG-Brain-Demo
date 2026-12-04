from collections.abc import Mapping
from itertools import pairwise
from typing import Annotated, Literal, Self

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, field_validator, model_validator

RegionName = Literal["frontal", "parietal", "temporal", "occipital"]
REGIONS: dict[RegionName, tuple[str, ...]] = {
    "frontal": ("Fp1", "Fp2", "F3", "F4", "F7", "F8", "Fz"),
    "parietal": ("P3", "P4", "Pz"),
    "temporal": ("T3", "T4", "T5", "T6"),
    "occipital": ("O1", "O2"),
}
CENTRAL_CHANNELS = ("C3", "C4", "Cz")
CHANNELS = (
    *REGIONS["frontal"],
    *CENTRAL_CHANNELS,
    *REGIONS["parietal"],
    *REGIONS["temporal"],
    *REGIONS["occipital"],
)
SOURCE_RATE_HZ = 500
PREVIEW_RATE_HZ = 50
SEGMENT_S = 60
SESSION_S = 2 * SEGMENT_S
WINDOW_COUNT = 23
PREVIEW_SAMPLES = SESSION_S * PREVIEW_RATE_HZ


def _six_significant_digits(value: float) -> float:
    return float(f"{value:.6g}")


def _three_decimals(value: float) -> float:
    return round(value, 3)


Metric = Annotated[float, Field(gt=0, allow_inf_nan=False), AfterValidator(_six_significant_digits)]
Sample = Annotated[float, Field(allow_inf_nan=False), AfterValidator(_three_decimals)]
Trace = Annotated[list[Sample], Field(min_length=PREVIEW_SAMPLES, max_length=PREVIEW_SAMPLES)]


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Segment(Contract):
    condition: Literal["rest", "task"]
    start_s: float
    end_s: float
    source_start_s: float
    source_end_s: float
    source_file: str = Field(pattern=r"^[^/\\]+$")
    source_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")


class SessionInfo(Contract):
    subject_id: str = Field(min_length=1)
    sampling_rate_hz: Literal[500]
    segments: tuple[Segment, Segment]


class Processing(Contract):
    filter_design: Literal["zero-phase FIR"]
    bandpass_hz: tuple[float, float]
    notch_hz: float
    window_s: int
    step_s: int
    welch_window: Literal["hamming"]
    welch_segment_s: int
    welch_overlap: float
    bands_hz: dict[str, tuple[float, float]]
    artifact_threshold_uv: float


class BandPowers(Contract):
    theta: Metric
    alpha: Metric
    beta: Metric


class Regions(Contract):
    frontal: BandPowers
    parietal: BandPowers
    temporal: BandPowers
    occipital: BandPowers


class Window(Contract):
    index: int = Field(ge=0, lt=WINDOW_COUNT)
    start_s: int
    end_s: int
    condition: Literal["rest", "transition", "task"]
    channels: dict[str, BandPowers]
    regions: Regions
    workload: Metric
    engagement: Metric
    artifact_flag: bool
    artifact_channels: list[str]

    @field_validator("channels")
    @classmethod
    def channels_are_canonical(cls, value: dict[str, BandPowers]) -> dict[str, BandPowers]:
        if tuple(value) != CHANNELS:
            raise ValueError(f"channels must be {', '.join(CHANNELS)}, in this order")
        return value

    @model_validator(mode="after")
    def flag_matches_channels(self) -> Self:
        if self.artifact_flag != bool(self.artifact_channels):
            raise ValueError("artifact_flag must say whether artifact_channels names any channel")
        if not set(self.artifact_channels) <= set(CHANNELS):
            raise ValueError("artifact_channels must name canonical channels")
        return self


class Metrics(Contract):
    schema_version: Literal[1]
    session: SessionInfo
    processing: Processing
    windows: list[Window] = Field(min_length=WINDOW_COUNT, max_length=WINDOW_COUNT)


class Traces(Contract):
    raw: Trace
    filtered: Trace


class PreviewChannels(Contract):
    Fz: Traces
    Pz: Traces


class SignalPreview(Contract):
    schema_version: Literal[1]
    subject_id: str = Field(min_length=1)
    sampling_rate_hz: Literal[50]
    duration_s: Literal[120]
    boundary_s: Literal[60]
    unit: Literal["uV"]
    channels: PreviewChannels


ZScore = Sample | None
Statistic = Annotated[float, Field(allow_inf_nan=False), AfterValidator(_six_significant_digits)]
EventMetric = Literal["workload", "engagement"]
EventType = Literal["workload_peak", "engagement_drop", "state_transition"]
Confidence = Literal["low", "medium", "high"]


class EventsSession(Contract):
    subject_id: str = Field(min_length=1)
    duration_s: Literal[120]
    boundary_s: Literal[60]
    window_s: int
    step_s: int
    metrics_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")


QualityStatus = Literal["ok", "low_quality", "insufficient_baseline"]


class Detection(Contract):
    scale: Literal["ln"]
    z_threshold: float
    min_consecutive_windows: int
    transition_windows: int
    min_baseline_windows: int
    min_clean_windows: int
    std_floor: float


class SessionQuality(Contract):
    status: QualityStatus
    clean_rest_windows: int = Field(ge=0)
    rest_windows: int = Field(ge=0)
    clean_task_windows: int = Field(ge=0)
    task_windows: int = Field(ge=0)
    flagged_windows: int = Field(ge=0)


class SeriesStats(Contract):
    mean: Statistic | None
    std: Statistic | None
    status: Literal["ok", "degenerate", "insufficient"]

    @model_validator(mode="after")
    def statistics_match_status(self) -> Self:
        missing = self.status == "insufficient"
        if (self.mean is None) != missing or (self.std is None) != missing:
            raise ValueError("mean and std are null exactly when the series is insufficient")
        return self


class RegionStats(Contract):
    theta: SeriesStats
    alpha: SeriesStats
    beta: SeriesStats
    engagement: SeriesStats


def _require_every_region(by_region: Mapping[RegionName, object]) -> None:
    if tuple(by_region) != tuple(REGIONS):
        raise ValueError(f"regions must be {', '.join(REGIONS)}, in this order")


class BaselineStats(Contract):
    window_indices: list[int]
    workload: SeriesStats
    engagement: SeriesStats
    regions: dict[RegionName, RegionStats]

    @model_validator(mode="after")
    def regions_are_complete(self) -> Self:
        _require_every_region(self.regions)
        return self


class RegionScores(Contract):
    theta_z: ZScore
    alpha_z: ZScore
    beta_z: ZScore
    engagement_z: ZScore


class WindowScores(Contract):
    index: int = Field(ge=0, lt=WINDOW_COUNT)
    start_s: int
    end_s: int
    condition: Literal["rest", "transition", "task"]
    artifact_flag: bool
    workload_z: ZScore
    engagement_z: ZScore
    regions: dict[RegionName, RegionScores]

    @model_validator(mode="after")
    def flagged_window_has_no_score(self) -> Self:
        _require_every_region(self.regions)
        scores = [self.workload_z, self.engagement_z]
        scores += [score for region in self.regions.values() for _, score in region]
        if self.artifact_flag and any(score is not None for score in scores):
            raise ValueError(f"window {self.index} is flagged and cannot hold a Z-score")
        return self

    def session_z(self, metric: EventMetric) -> float | None:
        return self.workload_z if metric == "workload" else self.engagement_z


class Event(Contract):
    event_id: str = Field(pattern=r"^evt-[0-9]{3}$")
    type: EventType
    metric: EventMetric
    start_s: int
    end_s: int
    window_indices: list[int] = Field(min_length=2)
    peak_value: Sample
    threshold_used: float
    primary_region: RegionName
    confidence: Confidence


class Events(Contract):
    schema_version: Literal[1]
    session: EventsSession
    detection: Detection
    quality: SessionQuality
    baseline_stats: BaselineStats
    windows: list[WindowScores] = Field(min_length=WINDOW_COUNT, max_length=WINDOW_COUNT)
    events: list[Event]

    @model_validator(mode="after")
    def events_rest_on_scored_windows(self) -> Self:
        if [window.index for window in self.windows] != list(range(WINDOW_COUNT)):
            raise ValueError("windows must be listed once each, in index order")
        if self.quality.status == "insufficient_baseline" and self.events:
            raise ValueError("a session with an insufficient baseline cannot hold events")
        scored = {
            metric: {w.index for w in self.windows if w.session_z(metric) is not None}
            for metric in ("workload", "engagement")
        }
        for event in self.events:
            if not set(event.window_indices) <= scored[event.metric]:
                raise ValueError(f"{event.event_id} cites a window without a {event.metric} score")
        return self


Profile = Literal["researcher", "coach"]
ValueKind = Literal["extreme_z", "mean_z_shift"]
NoticeKind = Literal["spliced_session", "non_clinical", "data_quality"]
Sha256 = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]


class EvidenceRef(Contract):
    event_id: str = Field(pattern=r"^evt-[0-9]{3}$")
    timestamp_s: int
    metric_value: Sample
    value_kind: ValueKind


class Chapter(Contract):
    chapter_id: str = Field(pattern=r"^ch-[0-9]{2}$")
    title: str
    start_s: int = Field(ge=0)
    end_s: int = Field(le=SESSION_S)
    narrative: str
    evidence_refs: list[EvidenceRef]

    @model_validator(mode="after")
    def interval_is_not_empty(self) -> Self:
        if self.start_s >= self.end_s:
            raise ValueError(f"{self.chapter_id} must end after it starts")
        return self


class Notice(Contract):
    kind: NoticeKind
    text: str = Field(min_length=1)


class Generation(Contract):
    provider: Literal["azure-ai-foundry"]
    served_model: str = Field(min_length=1)
    prompt_version: str = Field(min_length=1)
    events_sha256: Sha256


class Story(Contract):
    schema_version: Literal[1]
    session_id: str = Field(min_length=1)
    profile: Profile
    quality_status: QualityStatus
    generation: Generation
    notices: list[Notice]
    chapters: list[Chapter] = Field(min_length=1)

    @model_validator(mode="after")
    def chapters_follow_each_other(self) -> Self:
        for earlier, later in pairwise(self.chapters):
            if later.start_s < earlier.end_s:
                raise ValueError(f"{later.chapter_id} starts before {earlier.chapter_id} ends")
        cited = [ref.event_id for chapter in self.chapters for ref in chapter.evidence_refs]
        if len(cited) != len(set(cited)):
            raise ValueError("an event can be referenced only once")
        return self

    @model_validator(mode="after")
    def notices_match_quality(self) -> Self:
        expected: list[NoticeKind] = ["spliced_session", "non_clinical"]
        if self.quality_status != "ok":
            expected.append("data_quality")
        if [notice.kind for notice in self.notices] != expected:
            raise ValueError(f"a {self.quality_status} story needs the notices {expected}")
        return self


Verdict = Literal["pass", "fail"]
ViolationKind = Literal[
    "story_contract", "event_id", "timestamp", "value", "unsupported_expression"
]
ProseField = Literal["title", "narrative"]


class EvalInputs(Contract):
    events_sha256: Sha256
    story_sha256: Sha256


class CheckedCounts(Contract):
    values: int = Field(ge=0)
    timestamps: int = Field(ge=0)
    event_ids: int = Field(ge=0)
    evidence_refs: int = Field(ge=0)


class Violation(Contract):
    kind: ViolationKind
    chapter_id: str | None = Field(pattern=r"^ch-[0-9]{2}$")
    field: ProseField | None
    detail: str = Field(min_length=1)

    @model_validator(mode="after")
    def location_fits_kind(self) -> Self:
        whole_story = self.kind == "story_contract"
        if (self.chapter_id is None) != whole_story or (self.field is None) != whole_story:
            raise ValueError("only a story_contract violation has no chapter_id and no field")
        return self


class EvalReport(Contract):
    schema_version: Literal[1]
    session_id: str = Field(min_length=1)
    profile: Profile
    quality_status: QualityStatus
    verdict: Verdict
    inputs: EvalInputs
    checked: CheckedCounts
    violations: list[Violation]

    @model_validator(mode="after")
    def verdict_matches_violations(self) -> Self:
        if (self.verdict == "pass") != (not self.violations):
            raise ValueError("the verdict is pass exactly when there is no violation")
        return self


class ChapterDraft(Contract):
    chapter_id: str
    title: str
    narrative: str


class StoryDraft(Contract):
    chapters: list[ChapterDraft]
