# Requirements: M6 — Signal Pipeline Inspector

R1–R2 are copied into `TESTS.md` as properties P20–P21, with the wording in bold.

- **R1** — **The raw EEG, filtered EEG and Z-score charts stay on one time axis whatever the
  channel, metric and zoom, and show baseline, thresholds, events and artifact windows as the files
  hold them.** An unscored window is never drawn as zero or bridged by a line, no sample extreme
  disappears at any zoom, and hovering reads the three charts at the same instant.
- **R2** — **Moving between Story View and Pipeline Inspector keeps the session and the current
  time, with all data read from static files.** A time or event chosen in one view is the one shown
  by the other, and an unreadable `signal_preview.json` is named in the Inspector without taking the
  Story View down.

## Out of scope

- A Trust & Evals drawer, dropped from the roadmap.
- Changes to `src/`, to the data contracts or to anything under `data/samples/`.
- Channels other than `Fz` and `Pz`, spectra, band power charts, regional Z-scores over time.
- Playback controls in the Inspector, export, links to a view or a range.
- Layouts tuned for phones, dark theme, automated browser tests.
