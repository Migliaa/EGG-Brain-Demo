# Cognitive Load Storyteller

An interactive, zero-backend demo that turns noisy EEG recordings into a clear, verifiable story of mental effort — built for non-experts in 60 seconds, with full signal transparency underneath.

**[Live Demo →](https://cognitive-load-storyteller.vercel.app/app/)**

---

## Why this demo exists

Raw EEG signals are unreadable to non-specialists, while handing raw time-series directly to an LLM invites invented numbers and clinical over-interpretation.

This demo solves both sides with two linked views on three real PhysioNet recordings (`Subject 08 · Clear Spike`, `Subject 05 · Steady`, `Subject 01 · Noisy`):

- **Story View:** an anatomical 2D cortical map and a 4-section live inspector that translate cognitive load into plain language (`Coach`) or frequency-band Z-scores (`Researcher`) without losing the current timestamp.
- **Pipeline Inspector:** three synchronized views (`Raw EEG → Filtered EEG → Z-score`) showing exactly how the signal becomes events, including baseline bands, thresholds, and skipped artifact windows.

---

## Data Pipeline & Grounding Method

The system follows a **Deterministic Core, Probabilistic Shell** architecture: the LLM never sees raw EEG arrays, never computes metrics, and never decides chapter boundaries.

```text
PhysioNet .edf (Rest + Mental Arithmetic)
  └─ M1 · Signal Core (Python, MNE)     → 1–40 Hz band-pass, 50 Hz notch, Welch PSD, 4 cortical regions
  └─ M2 · Event Detector (Python)       → Per-subject rest baseline (μ, σ), Z-scores, |Z| ≥ 2.0 sustained rule, >150 µV artifact flags
  └─ M3 · Storyteller (Azure OpenAI)    → Titles & chapter prose only (Coach / Researcher); chapters & evidence_refs built in code
  └─ M4 · Grounding Gate (Python)       → Offline exact check on every cited number, timestamp, and event ID
  └─ M5–M6 · Static Web App (ES + SVG)  → Precomputed JSON replay, zero build step, zero external runtime calls
