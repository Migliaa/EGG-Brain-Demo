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
