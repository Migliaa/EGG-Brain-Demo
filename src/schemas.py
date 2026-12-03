from typing import Annotated, Literal, Self

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, field_validator, model_validator

REGIONS = {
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
