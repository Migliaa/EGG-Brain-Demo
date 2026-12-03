# Mission

Cognitive Load Storyteller is a portfolio demo of Applied AI and data storytelling on EEG signals.

## Problem

EEG recordings are noisy multichannel traces that only a specialist can read, and a language model
asked to explain them directly can state numbers and conclusions the signal does not support.

## Product

An interactive demo that turns an EEG session into a chaptered visual story about cognitive state
(mental workload, attention, the rest-to-task transition), with no physical hardware.

## Users

- Non-technical readers, recruiters and managers: understand within 60 seconds what is happening,
  through an animated 2D cortical map synchronized with narrative chapters (Story View).
- Engineers and CTOs: verify the deterministic signal transformation (Signal Pipeline Inspector)
  and the automated checks that the narrative is grounded (Trust & Evals drawer).

## Principles

- **Deterministic core, probabilistic shell.** All numerical work (filtering, PSD, band power,
  Z-scores, event detection) is deterministic Python (M1–M2). The language model (M3) never sees raw
  EEG arrays: it receives only the certified `events.json` and writes `story.json`.
- **Individual baseline.** Metrics are always normalized against the subject's own baseline.
- **Calibrated narrative.** Statements are probabilistic and anchored to cited data.
- **Declared simplifications.** The UI shows four cortical macro-regions in 2D, not deep structures
  in 3D. Ocular (EOG) and other artifacts are flagged by a deterministic per-window threshold; ICA is
  out of scope. The central channels `C3, C4, Cz` belong to no region and are excluded from the
  regional metrics.
- **Spliced session.** Each demo session joins a rest recording and an arithmetic recording of the
  same subject, so the transition at `t=60s` is real in task condition but not continuous in time,
  and the product says so.
- **Independent sessions.** The demo holds several sessions, one per subject, that are never joined
  or presented as one population.
- **Already cleaned source.** The authors of the dataset released the recordings after artifact
  removal (ICA and a 50 Hz notch), so the "raw" trace is the released signal, not the electrode
  signal.

## Non-goals

- Reading thoughts: scalp EEG measures macro-rhythms.
- Clinical diagnosis or health advice.
- Live acquisition from hardware.

## Data boundaries

- The only source data is the public PhysioNet dataset "EEG During Mental Arithmetic Tasks".
- Raw EEG samples never reach a language model, a judge or a tracing service; those receive only
  event data and generated narrative.
- API keys for the model provider and Langfuse come from environment variables or from the ignored
  `.env` file, and never reach the repository or the static site.
- The published site reads only precomputed JSON from `data/samples/` and calls no backend.
