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
| `openai` | story generation through a model deployed on Azure AI Foundry | M3 |
| `python-dotenv` | reading the model connection settings from the ignored `.env` file | M3 |

M4 adds no dependency: its grounding checks are pure Python and need no network.

## Frontend (M5–M6)

Static site in `app/`: HTML, CSS, vanilla ES modules and inline SVG with no build step, fed by the
JSON in `data/samples/` and deployable on GitHub Pages. It has no runtime package in M5.

| Technology | Use | From |
|---|---|---|
| `Node.js` 20+ | running the JavaScript tests with `node:test`; never needed to serve the site | M5 |
| Newsreader, Inter, JetBrains Mono | self-hosted `woff2` fonts in `app/fonts/`, SIL Open Font License | M5 |
| `Plotly.js` | signal charts | M6 |

## Data contracts

Each stage reads the files of the previous one and nothing else from it.

| File | Written by | Content |
|---|---|---|
| `metrics.json` | M1 | per-window band power, regional aggregates, workload, engagement, artifact flags |
| `signal_preview.json` | M1 | raw and filtered `Fz` and `Pz` traces downsampled to 50 Hz |
| `events.json` | M2 | detected events; the only input allowed to M3 |
| `story.<profile>.json` | M3 | one story per reader profile: notices and chapters with evidence references |
| `eval_report.<profile>.json` | M4 | grounding verdict, checked counts and violations of one story |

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

### `story.<profile>.json`

One file per profile, `researcher` and `coach`, in the session folder.

| Block | Content |
|---|---|
| `session_id`, `profile`, `quality_status` | subject, reader profile, status copied from the events |
| `generation` | provider, model named by the service, prompt version, SHA-256 of the source `events.json` |
| `notices` | written by code: spliced session, non-clinical use and, when the status is not `ok`, data quality |
| `chapters` | `chapter_id`, interval, title, narrative and `evidence_refs` (`event_id`, `timestamp_s`, `metric_value`, `value_kind`) |

Chapter boundaries, evidence and notices come from code; the model writes only titles and
narratives. `value_kind` tells the `extreme_z` of a peak or drop from the `mean_z_shift` of a
transition.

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
| LLM judge and Langfuse | not needed for a static demo of six precomputed stories: grounding is checked deterministically and offline, at the price of no automated check of meaning or register |
