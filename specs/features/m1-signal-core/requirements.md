# Requirements: M1 — Ingestion and signal core

R1–R3 are copied into `TESTS.md` as properties P7–P9, with the wording in bold.

- **R1** — **A PhysioNet `.edf` pair loads into the same filtered 120 s session every time, with
  10–20 channel names normalized and each window flagged for artifacts by a fixed rule.** The
  session is the last 60 s of rest followed by the first 60 s of arithmetic, on 19 channels,
  band-passed 1–40 Hz and notched at 50 Hz; a window is flagged when any filtered channel exceeds
  150 µV peak-to-peak, and names those channels. A recording that cannot yield this session, or a
  file not named `<subject>_1.edf` (rest) or `<subject>_2.edf` (task) after the requested subject,
  is refused with a message stating why.
- **R2** — **The session is exported as schema-validated `metrics.json` and `signal_preview.json`,
  or not at all.** Metrics cover 10 s windows every 5 s with theta, alpha and beta Welch power per
  channel and for the regions `frontal`, `parietal`, `temporal` and `occipital` (`F7` and `F8` are
  frontal; `C3`, `C4` and `Cz` belong to no region), plus workload and engagement. The preview holds
  raw and filtered `Fz` and `Pz` at 50 Hz. `data/samples/` holds this pair of files for three
  independent sessions, each built from one subject: `Subject08` (default), `Subject05` (low
  variation) and `Subject01` (many artifacts).
- **R3** — **The same input produces byte-for-byte the same JSON artifacts.** This holds across
  separate runs and input folders, with the same installed dependency versions on the same platform.

## Out of scope

- Baseline, Z-scores and event detection (M2).
- Joining or comparing subjects, and selecting a session in the site (M5).
- Downloading data from code, other datasets, other sampling rates or montages.
- ICA, re-referencing, channel interpolation, removal of flagged windows.
- Byte identity across operating systems or dependency versions.
