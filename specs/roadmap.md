# Roadmap

Each milestone is one pull request with its own feature spec in
`specs/features/<milestone>-<name>/`, such as `m1-signal-core/`. Splitting a milestone needs the
human's explicit approval.

| Milestone | Scope | Location |
|---|---|---|
| M1 | Ingestion and signal core | `src/signal_core/`, `src/schemas.py` |
| M2 | Event and anomaly detector | `src/event_detector/` |
| M3 | Grounded storyteller | `src/storyteller/` |
| M4 | Grounding and faithfulness evals | `src/evals/` |
| M5 | Interactive Story View (page 1) | `app/` |
| M6 | Signal Pipeline Inspector and Trust & Evals drawer (page 2) | `app/` |

## M1 — Ingestion and signal core

- Reproducible loading of three independent sessions from PhysioNet "EEG During Mental Arithmetic
  Tasks" (500 Hz, 19 channels, 10–20 system), one per subject (`Subject08`, `Subject05`,
  `Subject01`): the last 60 s of rest (`SubjectXX_1.edf`, the baseline) joined with 60 s of mental
  arithmetic (`SubjectXX_2.edf`) into a 120 s session.
- Band-pass 1–40 Hz and 50 Hz notch; a window gets `artifact_flag = True` when peak-to-peak exceeds
  a physical threshold such as 150 µV.
- 10 s windows with a 5 s step; Welch PSD on theta (4–8 Hz), alpha (8–13 Hz) and beta (13–30 Hz).
- Regions: `frontal` (`Fp1, Fp2, F3, F4, F7, F8, Fz`), `parietal` (`P3, P4, Pz`), `temporal`
  (`T3, T4, T5, T6`), `occipital` (`O1, O2`). The central channels `C3, C4, Cz` are excluded from
  every region.
- Workload = frontal theta / parietal alpha; engagement = beta / (alpha + theta).
- Output: `metrics.json` and `signal_preview.json`, validated by Pydantic and byte-for-byte
  deterministic.

## M2 — Event and anomaly detector

- Individual baseline (mean and standard deviation) on the first 60 s, Z-score normalization,
  deterministic detection of workload peaks, attention drops and state transitions.
- Output: `events.json` with `event_id`, `start_s`, `end_s`, `metric`, `peak_value`,
  `threshold_used`, `primary_region`, `confidence`.

## M3 — Grounded storyteller

- Structured `story.json` where every chapter cites `evidence_refs` (`event_id`, `timestamp_s`,
  `metric_value`).
- Two reader profiles, `researcher` and `coach`, on the same data; no computation by the model.

## M4 — Grounding and faithfulness evals

- Level 1, deterministic: reject a story containing numbers, percentages, timestamps or `event_id`
  values absent from M1 or M2.
- Level 2, binary LLM judge on Langfuse: semantic faithfulness, fit with the reader profile, no
  clinical over-interpretation.
- Output: `eval_report.json` and a comparison report on a small golden set of sessions and profiles.

## M5 — Interactive Story View

- Animated 2D SVG cortical map of the four regions: color is the dominant band, opacity and glow the
  Z-score, with plain-language tooltips.
- Timeline with play and pause, synchronized both ways with the map and the chapters; reader profile
  selector; instant replay of precomputed sessions.

## M6 — Signal Pipeline Inspector and Trust & Evals drawer

- Three stacked Plotly charts with a shared time axis: raw EEG, filtered EEG, workload and
  engagement Z-score with baseline band, thresholds and events; channel selector (`Fz`, `Pz`) and
  metric toggle.
- A discreet `Trust & Evals` header button opening a drawer on the current session: `events.json`
  and `story.json` side by side with evidence highlighted, the pass or fail verdict from
  `eval_report.json`, and three declared design tradeoffs.
