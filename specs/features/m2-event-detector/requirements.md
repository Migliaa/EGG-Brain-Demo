# Requirements: M2 — Event and anomaly detector

R1–R3 are copied into `TESTS.md` as properties P10–P12, with the wording in bold.

- **R1** — **Every Z-score is measured against the subject's own clean rest windows, and a baseline
  that cannot support it yields a stated status instead of a number.** Workload, engagement and the
  regional powers are scored on the log scale for every clean window; flagged windows have no
  score. Under 4 clean rest windows the session is `insufficient_baseline`, a series without
  variance is `degenerate`, and a session with under 8 of 11 clean windows in rest or task is
  `low_quality`.
- **R2** — **Events come only from sustained clean windows crossing a fixed threshold, so an
  artifact is never promoted to an event.** Workload peaks, engagement drops and state transitions
  are exported in a schema-validated `events.json` with the baseline statistics, the Z series and,
  per event, `event_id`, type, interval, evidence windows, metric, peak value, threshold, primary
  region and confidence. An invalid `metrics.json` is refused with a message and writes nothing.
- **R3** — **The committed `events.json` of the three demo sessions is byte for byte what the
  detector produces from their committed `metrics.json`.** `Subject08` shows a sustained workload
  peak over the task, `Subject05` shows no event, and `Subject01` is reported as `low_quality` with
  low-confidence events only.

## Out of scope

- Narrative, reader profiles and any model call (M3); evals (M4); charts and map (M5–M6).
- Changes to M1 code, contracts or committed `metrics.json` and `signal_preview.json`.
- Comparing or pooling subjects.
- Engagement-rise and workload-drop peaks, per-region events, per-subject thresholds.
- Statistical significance, multiple-comparison correction, learned detectors.
