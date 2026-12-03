# Tech Stack

A dependency not listed here needs an update to this file in the PR that adds it.

## Core

- Python 3.11+
- `pytest`, `ruff`, `mypy` (strict)
- `setuptools`, only to install `src/` into the virtualenv

## Pipeline (M1–M4)

| Technology | Use | From |
|---|---|---|
| `MNE-Python` | reading `.edf` files and filtering | M1 |
| `NumPy` | numerical computation | M1 |
| `Pydantic v2` | data contracts and structured outputs in `src/schemas.py` | M1 |
| LLM SDK (provider chosen in the M3 spec) | story generation and judging | M3 |
| `Langfuse` | tracing and the binary LLM judge | M3–M4 |

## Frontend (M5–M6)

Static site in `app/`: HTML, CSS, vanilla JavaScript, inline SVG and `Plotly.js`, fed by the JSON in
`data/samples/` and deployable on GitHub Pages.

## Data contracts

Each stage reads the files of the previous one and nothing else from it.

| File | Written by | Content |
|---|---|---|
| `metrics.json` | M1 | per-window band power, regional aggregates, workload, engagement, artifact flags |
| `signal_preview.json` | M1 | raw and filtered `Fz` and `Pz` traces downsampled to 50 Hz |
| `events.json` | M2 | detected events; the only input allowed to M3 |
| `story.json` | M3 | chapters with evidence references |
| `eval_report.json` | M4 | grounding and faithfulness verdicts |

### `events.json`

| Block | Content |
|---|---|
| `session` | subject, duration, boundary, window and step, SHA-256 of the source `metrics.json` |
| `detection` | log scale, thresholds, minimum window counts, variance floor |
| `quality` | `ok`, `low_quality` or `insufficient_baseline`, with clean and flagged window counts |
| `baseline_stats` | clean rest windows used; mean, standard deviation and status of each log series |
| `windows` | the 23 windows with workload, engagement and regional Z-scores, null where unusable |
| `events` | `event_id`, type, metric, interval, evidence windows, peak value, signed threshold, primary region, confidence |

An event cites only clean windows that have a score for its metric. For a `state_transition`,
`peak_value` is the mean Z after the boundary minus the mean Z before it, and the sign of
`threshold_used` names the threshold crossed, which on a return to baseline differs from the
direction of the shift.

## Target layout

```
src/schemas.py
src/signal_core/
src/event_detector/
src/storyteller/
src/evals/
app/
data/samples/
```

## Excluded

| Technology | Reason |
|---|---|
| ICA artifact removal | out of scope; artifacts are flagged by threshold |
| 3D brain rendering | suggests spatial precision on deep structures that scalp EEG lacks |
| Live backend | the demo must be static, with no cold start |
| Frontend frameworks and build steps | two static pages do not need them |
| Numerical computation by the language model | numbers come only from the deterministic core |
