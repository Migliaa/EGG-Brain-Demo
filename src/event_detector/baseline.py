import math
import statistics
from collections.abc import Iterable, Sequence

from schemas import (
    REGIONS,
    BandPowers,
    BaselineStats,
    Metrics,
    RegionName,
    RegionScores,
    RegionStats,
    SeriesStats,
    SessionQuality,
    Window,
    WindowScores,
)

MIN_BASELINE_WINDOWS = 4
MIN_CLEAN_WINDOWS = 8
STD_FLOOR = 1e-6

LogValues = dict[str, float]


def session_logs(window: Window) -> LogValues:
    return {"workload": math.log(window.workload), "engagement": math.log(window.engagement)}


def region_logs(window: Window, region: RegionName) -> LogValues:
    powers: BandPowers = getattr(window.regions, region)
    return {
        "theta": math.log(powers.theta),
        "alpha": math.log(powers.alpha),
        "beta": math.log(powers.beta),
        "engagement": math.log(powers.beta / (powers.alpha + powers.theta)),
    }


def _clean(metrics: Metrics, condition: str) -> list[Window]:
    return [w for w in metrics.windows if w.condition == condition and not w.artifact_flag]


def assess_quality(metrics: Metrics) -> SessionQuality:
    clean_rest = len(_clean(metrics, "rest"))
    clean_task = len(_clean(metrics, "task"))
    if clean_rest < MIN_BASELINE_WINDOWS:
        status = "insufficient_baseline"
    elif min(clean_rest, clean_task) < MIN_CLEAN_WINDOWS:
        status = "low_quality"
    else:
        status = "ok"
    return SessionQuality.model_validate(
        {
            "status": status,
            "clean_rest_windows": clean_rest,
            "rest_windows": sum(w.condition == "rest" for w in metrics.windows),
            "clean_task_windows": clean_task,
            "task_windows": sum(w.condition == "task" for w in metrics.windows),
            "flagged_windows": sum(w.artifact_flag for w in metrics.windows),
        }
    )


def _fit_series(values: Sequence[float]) -> SeriesStats:
    if len(values) < MIN_BASELINE_WINDOWS:
        return SeriesStats(mean=None, std=None, status="insufficient")
    deviation = statistics.stdev(values)
    return SeriesStats(
        mean=statistics.fmean(values),
        std=deviation,
        status="degenerate" if deviation < STD_FLOOR else "ok",
    )


def _fit(samples: Sequence[LogValues], names: Iterable[str]) -> dict[str, SeriesStats]:
    return {name: _fit_series([sample[name] for sample in samples]) for name in names}


def fit_baseline(metrics: Metrics) -> BaselineStats:
    rest = _clean(metrics, "rest")
    session = _fit([session_logs(w) for w in rest], ("workload", "engagement"))
    regions = {
        region: RegionStats.model_validate(
            _fit([region_logs(w, region) for w in rest], RegionStats.model_fields)
        )
        for region in REGIONS
    }
    return BaselineStats(
        window_indices=[w.index for w in rest],
        workload=session["workload"],
        engagement=session["engagement"],
        regions=regions,
    )


def _z(value: float, stats: SeriesStats) -> float | None:
    if stats.status != "ok" or stats.mean is None or stats.std is None:
        return None
    return (value - stats.mean) / stats.std


def _region_scores(window: Window, region: RegionName, stats: RegionStats) -> RegionScores:
    return RegionScores.model_validate(
        {
            f"{name}_z": None if window.artifact_flag else _z(value, getattr(stats, name))
            for name, value in region_logs(window, region).items()
        }
    )


def _window_scores(window: Window, baseline: BaselineStats) -> WindowScores:
    logs = session_logs(window)
    clean = not window.artifact_flag
    return WindowScores(
        index=window.index,
        start_s=window.start_s,
        end_s=window.end_s,
        condition=window.condition,
        artifact_flag=window.artifact_flag,
        workload_z=_z(logs["workload"], baseline.workload) if clean else None,
        engagement_z=_z(logs["engagement"], baseline.engagement) if clean else None,
        regions={
            region: _region_scores(window, region, stats)
            for region, stats in baseline.regions.items()
        },
    )


def score(metrics: Metrics, baseline: BaselineStats) -> list[WindowScores]:
    return [_window_scores(window, baseline) for window in metrics.windows]
