# Plan: M2 — Event and anomaly detector

## Approach

A pure function from one `metrics.json` to one `events.json`: validate with the M1 `Metrics`
contract, take the clean rest windows as baseline, turn workload, engagement and regional powers
into Z-scores of their natural logarithm, detect events on the clean windows, validate, write.
M2 reads nothing but `metrics.json` and changes nothing in M1.

## Facts measured on the committed sessions (2026-12-03)

Computed with a throwaway script applying the rules below.

| Subject | Clean rest / task windows | Status | Events |
|---|---|---|---|
| 08 | 11 of 11 / 11 of 11 | `ok` | workload peak 60–120 s (max Z 5.9, parietal); workload transition at 60 s (shift 3.6) |
| 05 | 11 of 11 / 11 of 11 | `ok` | none: two isolated windows reach Z 2.08 and 2.01 and no two consecutive ones reach 2 |
| 01 | 4 of 11 / 4 of 11 | `low_quality` | workload peaks 70–85 s and 90–105 s (max Z 4.5, frontal); an isolated Z of 5.6 at 55–65 s is dropped |

- No demo session produces an engagement drop: the lowest clean task Z is -1.1 (`Subject01`). The
  behavior is exercised by synthetic fixtures only.
- On a linear scale `Subject08` workload reaches Z 18.6, because the ratio is strongly skewed; on
  the log scale it reaches 5.9.
- The four clean rest windows of `Subject01` (starting at 10, 25, 30 and 35 s) overlap and cover
  30 s of distinct signal.

## Decisions

| Topic | Choice |
|---|---|
| Scale | Z-score of the natural logarithm; band powers and their ratios are positive and skewed |
| Baseline windows | `condition == "rest"` and `artifact_flag == false`; the window starting at 55 s is excluded |
| Statistics | mean and sample standard deviation (n − 1) |
| Series | `workload`, `engagement`, and for each region `theta`, `alpha`, `beta`, `engagement` = beta / (alpha + theta) |
| Flagged windows | every Z is `null`, so no artifact value can reach M3 or the site |
| Too few windows | under 4 clean rest windows: status `insufficient_baseline`, null statistics and Z, no events; the file is still written |
| Zero variance | a series with standard deviation under 1e-6 has status `degenerate` and null Z; other series are unaffected |
| Session status | `insufficient_baseline`; else `low_quality` under 8 clean windows of 11 in rest or in task; else `ok` |
| Eligible windows | every clean window of the session, baseline ones included |
| Workload peak | at least 2 consecutive windows with workload Z ≥ 2 |
| Engagement drop | at least 2 consecutive windows with engagement Z ≤ -2 |
| Gaps | a flagged or below-threshold window ends the run; runs are never bridged |
| State transition | at a boundary `t`, the two windows ending by `t` and the two starting at or after `t` are clean, one pair has both `abs(Z) < 2` and the other both beyond the same threshold; applies to workload and engagement |
| Neighbouring transitions | among consecutive qualifying boundaries of one metric and direction, the largest shift wins; ties go to the earlier |
| Interval | peak and drop: start of the first window to end of the last; transition: `t - 15` to `t + 15` |
| `peak_value` | peak: highest Z; drop: lowest Z; transition: mean Z after minus mean Z before |
| `primary_region` | change of the log value from its baseline mean, at the peak window or averaged over the pair beyond threshold: for workload the larger of frontal theta rise and parietal alpha fall (signs reversed below baseline); for engagement the region moving most on the side of the threshold crossed; changes are compared at 3 decimals and ties follow the region order |
| `confidence` | `low` when the session is `low_quality`; else `high` for a peak or drop of 3 or more windows with `abs(peak_value) ≥ 3`, or a transition with `abs(peak_value) ≥ 3`; else `medium` |
| Order and ids | events sorted by `start_s`, type, metric; ids `evt-001`, … |
| Precision | Z and `peak_value` 3 decimals, statistics 6 significant digits; thresholds are compared with the rounded Z, so every event can be checked from the published series |
| Traceability | `events.json` records the SHA-256 of the `metrics.json` it came from |
| Publication | staged and renamed; a failure leaves the previous file |
| Dependencies | none new |

The threshold of 2 and the minimum of 2 windows are conventional values, kept as first proposed.
The transition rule was changed after seeing the data (see below), and the minimum of 4 baseline
windows is the exact count of `Subject01`.

## Alternatives rejected

- Linear Z-scores: easier to read, but they inflate rises and compress falls of a skewed ratio.
- Median and MAD: more robust, but the roadmap fixes mean and standard deviation, and with 4
  windows neither is reliable.
- Transition as a shift of at least 2 between the means of two adjacent pairs: it fires inside the
  rest baseline of `Subject08` (at 15 s) and `Subject05` (workload and engagement).
- Transition taken from the known boundary at 60 s: it would report the study design as a finding.
- Numeric confidence: a score between 0 and 1 would read as a probability it is not.
- Z-scores on flagged windows with a flag beside them: M3 receives `events.json`, and M4 would
  accept any number found there.
- No output for an insufficient baseline: the site and M3 need to say why there is no story.

## Modules and interfaces

```
src/schemas.py                  Events, SessionQuality, BaselineStats, SeriesStats, WindowScores, Event
src/event_detector/baseline.py  fit_baseline(metrics) -> BaselineStats; score(metrics, baseline) -> list[WindowScores]
src/event_detector/detect.py    detect(metrics, baseline, scores, quality) -> list[Event]
src/event_detector/report.py    build_events(metrics, metrics_sha256) -> Events; write_events(events, out_dir)
src/event_detector/__main__.py  python -m event_detector --metrics <metrics.json> --out <dir>
```

`events.json`:

```
schema_version    1
session           subject_id, duration_s, boundary_s, window_s, step_s, metrics_sha256
detection         scale "ln", z_threshold, min_consecutive_windows, transition_windows,
                  min_baseline_windows, min_clean_windows, std_floor
quality           status, clean_rest_windows, rest_windows, clean_task_windows, task_windows,
                  flagged_windows
baseline_stats    window_indices, workload, engagement,
                  regions.<region>.{theta, alpha, beta, engagement}
                  each series: {mean, std, status: ok | degenerate | insufficient}
windows[23]       index, start_s, end_s, condition, artifact_flag, workload_z, engagement_z,
                  regions.<region>.{theta_z, alpha_z, beta_z, engagement_z}
events[]          event_id, type: workload_peak | engagement_drop | state_transition,
                  metric: workload | engagement, start_s, end_s, window_indices, peak_value,
                  threshold_used (signed), primary_region, confidence: low | medium | high
```

The schema itself refuses an event citing a flagged window or a window with a null Z for its
metric, a non-null Z on a flagged window, and any event under `insufficient_baseline`.

## Steps

1. Add P10–P12 from `requirements.md` to `TESTS.md`, with the limits under "Not covered".
2. Write `tests/synthetic_metrics.py` (builds a `Metrics` from per-window values, no `.edf`), then
   each test of `validation.md` before the code it checks.
3. Add the contracts to `src/schemas.py`; implement baseline, detection, report, command line.
4. Add `event_detector` to `pyproject.toml` (packages and mypy) and describe `events.json` in the
   data contracts of `specs/tech-stack.md`.
5. Generate the three `events.json`; extend `data/samples/README.md` with the command and the
   events of each session, including the empty and the low-quality case.

## Risks

- With 11 overlapping windows, 4 for `Subject01`, the standard deviation is a weak estimate and
  can be too small, which inflates Z. `low_quality` caps confidence but does not correct it.
- Baseline windows are also eligible for events and were used to fit the threshold they are
  compared with, so events during rest are less likely than on independent data.
- `Subject05` sits at the threshold (2.08, 2.01); a threshold or minimum run chosen differently
  would change its empty result. M3 must be able to narrate a session without events.
- A state transition usually accompanies a peak or drop; M3 must not count them as two phenomena.
- `primary_region` of workload can only be `frontal` or `parietal`, by construction of the metric.
- The transition at 60 s falls on the splice of two recordings.

## Open questions

None. Log scale, minimum of 4 clean rest windows, transition rule, categorical confidence and null
Z on flagged windows were decided with the human on 2026-12-03.
