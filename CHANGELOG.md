# Changelog

All notable changes follow [Keep a Changelog](https://keepachangelog.com/).

## [Unreleased]

### Added

- A command line that turns a rest and a mental arithmetic `.edf` recording of one subject, named as in the dataset, into a filtered 120 s session, refusing recordings that cannot yield it with a message stating why.
- Schema-validated `metrics.json` (band power per channel and region, workload, engagement, artifact flags per window) and `signal_preview.json` (raw and filtered `Fz` and `Pz`), byte-identical for the same input and installed versions on one platform.
- Three precomputed demo sessions in `data/samples/`: a default one, one with low variation and one with many artifacts.

### Changed

- Setup now installs the project and its pinned dependencies with `pip install -e . pytest ruff mypy`.
