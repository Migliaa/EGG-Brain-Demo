# Changelog

All notable changes follow [Keep a Changelog](https://keepachangelog.com/).

## [Unreleased]

### Added

- A command line that turns a rest and a mental arithmetic `.edf` recording of one subject, named as in the dataset, into a filtered 120 s session, refusing recordings that cannot yield it with a message stating why.
- Schema-validated `metrics.json` (band power per channel and region, workload, engagement, artifact flags per window) and `signal_preview.json` (raw and filtered `Fz` and `Pz`), byte-identical for the same input and installed versions on one platform.
- Three precomputed demo sessions in `data/samples/`: a default one, one with low variation and one with many artifacts.
- A command line that turns the `metrics.json` of a session into a schema-validated `events.json` with sustained workload peaks, engagement drops and state transitions, measured against the subject's own clean rest windows, refusing an invalid input with a message and writing nothing.
- A stated session status (`ok`, `low_quality`, `insufficient_baseline`) and a per-event confidence, with no score for windows flagged for artifacts.
- Precomputed `events.json` for the three demo sessions, byte-identical to what the detector produces from their committed `metrics.json`.

### Changed

- Setup now installs the project and its pinned dependencies with `pip install -e . pytest ruff mypy`.
