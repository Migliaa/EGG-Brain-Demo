# Plan: M1 — Ingestion and signal core

## Approach

A pure pipeline over two local `.edf` files: load and normalize, filter and resample each full
recording, crop (last 60 s of rest, first 60 s of task), concatenate, window, compute, validate,
write. Filtering before cropping keeps the filter from ringing across the splice at `t=60s`.
No code in M1 opens a network connection: the user downloads the files into `data/raw/`.

## Facts measured on the dataset (2026-12-03)

- Each file has 19 scalp channels named `EEG Fp1` …, plus `EEG A2-A1` and `ECG ECG`, at 500 Hz.
  Rest files checked are longer than 60 s (usually 182 s), task files about 62 s.
- The released recordings are already cleaned: the dataset page reports ICA artifact removal and a
  50 Hz notch, and `Subject00` declares `HP 0.5 Hz, LP 45 Hz, 50 Hz` in its header. Our filters
  therefore change little, and the "raw" trace is the released signal, not the electrode signal.
- Windows flagged out of 23 at 150 µV (any of the 19 channels, after filtering):

| Subject | Count quality | Flagged | Workload rest → task | Engagement rest → task |
|---|---|---|---|---|
| 00 | bad | 0 | 0.23 → 0.50 | 0.27 → 0.35 |
| 01 | good | 14 | 0.63 → 1.12 | 0.61 → 0.41 |
| 02 | good | 5 | 0.47 → 0.30 | 0.53 → 0.74 |
| 03 | good | 5 | 0.16 → 0.33 | 0.17 → 0.23 |
| 04 | bad | 8 | 0.42 → 0.85 | 0.33 → 0.44 |
| 05 | good | 0 | 0.14 → 0.23 | 0.14 → 0.14 |
| 07 | good | 2 | 0.35 → 0.90 | 0.27 → 0.25 |
| 08 | good | 0 | 0.23 → 1.13 | 0.23 → 0.34 |

  Only these 8 of 36 subjects were checked, with a throwaway script; workload and engagement are
  means of the windows lying fully inside each condition, flagged ones included.

## Decisions

| Topic | Choice |
|---|---|
| Demo sessions | three independent sessions, one folder each under `data/samples/`, never joined across subjects |
| Default session | `Subject08`: clear workload rise and no flagged window; it is selected on the result, and the sample README says so |
| Low-variation session | `Subject05`: good counter, no flagged window, modest workload rise and flat engagement, shown so the default is not read as typical |
| Noisy session | `Subject01`: 14 of 23 windows flagged, shown to exercise signal-quality handling |
| Filtering | MNE zero-phase FIR, band-pass 1–40 Hz then 50 Hz notch |
| Artifact flag | peak-to-peak strictly above 150 µV on any of the 19 filtered channels; flagged windows keep their metrics and list the offending channels, and M2 decides what to do with them |
| Spectrum | Welch, 2 s Hamming segments, 50% overlap; band power in µV² over `[low, high)` |
| Regional power | mean of the channel band powers in the region |
| Workload | mean frontal theta / mean parietal alpha |
| Engagement | beta / (alpha + theta), each averaged over the 16 channels that belong to a region |
| Same subject | the two files must be named `<subject>_1.edf` and `<subject>_2.edf`, as in the dataset, so recordings of different subjects cannot be joined by mistake |
| Sampling rate | each of the 19 channels is checked in the EDF header, because MNE silently upsamples slower channels |
| Publication | both files are staged first; if replacing one fails, the previous ones are restored |
| Window condition | `rest`, `transition` (the single window starting at 55 s) or `task` |
| Preview | anti-aliased resampling to 50 Hz of the full recording, then cropping |
| Determinism | identical bytes for identical input and installed versions on one platform; fixed field order, LF, 6 significant digits for metrics, 3 decimals for preview samples, no timestamps or paths |
| Dependencies | `mne==1.13.2`, `numpy==2.4.6`, `pydantic==2.14.4`, exact pins that resolve on Python 3.11 to 3.14 |
| Typing of MNE | MNE ships no `py.typed`, so `stubs/mne/` declares only the functions used and the mypy settings stay as strict as they are |
| Offline fixture | a small EDF writer in `tests/` produces synthetic recordings at test time |

## Alternatives rejected

- Cropping before filtering: puts filter edge effects on the splice and on both ends of the session.
- Automatic download from PhysioNet: adds network code and failure modes to a deterministic core.
- Committed binary `.edf` fixture: `*.edf` is ignored by Git and its content cannot be reviewed.
- Writing the fixture with `edfio`: one more dependency for test data only.
- `ignore_missing_imports` for MNE: every call into the library would become unchecked.
- ICA: excluded by `specs/tech-stack.md`.
- One demo session only: any single subject would suggest that its response is the usual one.
- Engagement over frontal and parietal channels only: drops temporal and occipital regions that the
  other regional metrics show.
- Byte identity across Windows and Linux: needs coarser rounding and still could not be guaranteed.

## Modules and interfaces

```
src/schemas.py                 Metrics, SignalPreview and their parts (Pydantic v2, extra="forbid")
src/signal_core/ingest.py      load_recording(path) -> Recording      19 channels, canonical order, µV
src/signal_core/filtering.py   filter_recording(rec) -> Recording
src/signal_core/session.py     build_session(subject_id, rest, task) -> Session   raw/filtered, 500/50 Hz
src/signal_core/metrics.py     compute_metrics(session) -> Metrics
src/signal_core/artifacts.py   flag_window(samples_uv) -> list of channel names
src/signal_core/export.py      write_artifacts(metrics, preview, out_dir)
src/signal_core/__main__.py    python -m signal_core --rest <edf> --task <edf> --subject <id> --out <dir>
stubs/mne/                     type declarations for the MNE calls used
```

`metrics.json`: `schema_version`, `session` (subject, sampling rate, two segments with condition,
bounds, source file name and SHA-256), `processing` (filters, window, step, bands, threshold),
`windows[]` (`index`, `start_s`, `end_s`, `condition`, `channels`, `regions`, `workload`,
`engagement`, `artifact_flag`, `artifact_channels`).

`signal_preview.json`: `schema_version`, `subject_id`, `sampling_rate_hz` (50), `duration_s` (120),
`boundary_s` (60), `unit` (`uV`), `channels.Fz|Pz.raw|filtered` (6000 samples each).

## Steps

1. Replace `src/app/` with `src/schemas.py` and `src/signal_core/`; add the pins to
   `pyproject.toml`, point mypy at `signal_core`, `schemas` and `stubs/`, update the layout in
   `AGENTS.md`, make CI and the README setup install the project with its dependencies.
2. Add P7–P9 from `requirements.md` to `TESTS.md`, with the limits under "Not covered".
3. Write the synthetic EDF writer, then each test of `validation.md` before the code it checks.
4. Implement schemas, ingestion, filtering, session, artifacts, metrics, export, command line.
5. Generate `data/samples/Subject08/`, `Subject05/` and `Subject01/` from the real files; add
   `data/samples/README.md` with the default session, why each subject is there, the download
   commands, the ODC-By 1.0 attribution and the dataset citation.
6. In `specs/mission.md` declare that the source recordings are already cleaned by their authors
   and that the demo holds several independent sessions; in `specs/roadmap.md` replace the single
   session of M1 with these three.

## Risks

- `Subject08` was picked for its effect, so no claim about typical response can rest on it.
- `Subject05` shows a modest workload rise and flat engagement, so M2 may detect few events on it.
- `Subject01` values in the table come mostly from flagged windows, so its apparent workload rise
  may reflect artifacts; M2 must decide how flagged windows enter baseline and events.
- The released data limits what the raw/filtered comparison in M6 can show.
- 150 µV on any channel flags most of some sessions (`Subject01`: 14 of 23).
- Byte identity between Windows and Linux is not promised, since FFT results may differ in the last
  bits and rounding only makes a difference unlikely.
- `scipy`, used by MNE, is not pinned.

## Open questions

None. The demo sessions, the engagement channels and the scope of byte identity were decided with
the human on 2026-12-03.
