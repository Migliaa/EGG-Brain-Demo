# Changelog

All notable changes follow [Keep a Changelog](https://keepachangelog.com/).

## [Unreleased]

### Added

- A command line that turns a rest and a mental arithmetic `.edf` recording of one subject, named as in the dataset, into a filtered 120 s session, refusing recordings that cannot yield it with a message stating why.
- Schema-validated `metrics.json` (band power per channel and region, workload, engagement, artifact flags per window) and `signal_preview.json` (raw and filtered `Fz` and `Pz`), byte-identical for the same input and installed versions on one platform.
- Three precomputed demo sessions in `data/samples/`: a default one, one with low variation and one with many artifacts.
- A command line that turns the `metrics.json` of a session into a schema-validated `events.json` with sustained workload peaks, engagement drops and state transitions, measured against the subject's own clean rest windows, refusing an invalid input with a message and writing nothing.
- A stated session status (`ok`, `low_quality`, `insufficient_baseline`) and a per-event confidence, with no score for windows flagged for artifacts.
- A command line that turns the `events.json` of a session into a `researcher` and a `coach` story through a model deployed on Azure AI Foundry, with chapters, evidence references and notices written by code, publishing nothing when a draft departs from the events or uses clinical terms.
- Model connection settings read from an ignored `.env` file, which replaces the machine's variables, or from the environment without it.
- Six precomputed demo stories, one per session and reader profile.
- Precomputed `events.json` for the three demo sessions, byte-identical to what the detector produces from their committed `metrics.json`.
- A command line that checks each story of a session against its `events.json` without network or model and writes an `eval_report.<profile>.json` with the verdict, the checked counts and every violation, refusing unsupported numbers, times and event ids, derived expressions and broken story rules, and keeping the previous reports when a run cannot complete.
- Six precomputed grounding reports, one per demo story, byte-identical to what the command produces from the committed events and stories.
- A static Story View that replays the three demo sessions with both reader profiles: a 2D cortical map of four regions, a timeline with artifact windows and events, and, for the current moment, its context, its signal in plain words or in scores, the story chapter and the events as evidence, synchronized in both directions.
- A fact-check badge that shows the verdict, the checked references and any violation of the report of the shown story, says what the check does not cover, and never shows a pass when that report is missing or names another session or profile.

- A Pipeline Inspector view, switched from the header, with raw and filtered `Fz` or `Pz` and the workload or engagement Z-score on one time axis, baseline band, thresholds, events and artifact windows, zoom, pan, a readout at the pointed instant, and the session and current time shared with the Story View.

### Changed

- Running the tests now also needs Node 20 or later.
- Setup now installs the project and its pinned dependencies with `pip install -e . pytest ruff mypy`.
