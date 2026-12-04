# Requirements: M5 — Interactive Story View

R1–R2 are copied into `TESTS.md` as properties P18–P19, with the wording in bold.

- **R1** — **Timeline, cortical map, chapters and evidence references stay synchronized in both
  directions, and switching reader profile keeps the current moment.** The map shows the dominant
  band and the size of its Z-score against the rest baseline for the window at that time, and a
  region without a score is shown as unusable, never as zero. Selecting a chapter or an evidence
  reference moves the timeline and the map. Playback starts by itself just before the task and yields
  to the reader.
- **R2** — **The three demo sessions replay with both profiles and their grounding reports from
  static files alone, with no backend and no model call, and the page never claims more than those
  files say.** A session without events and a session of low quality are shown as such, and the
  grounding badge shows a pass only when the report of that session and profile says so.

## Out of scope

- Signal Pipeline Inspector, Plotly charts, `signal_preview.json` and the full Trust & Evals drawer
  (M6).
- Changes to `src/`, to the data contracts or to anything under `data/samples/`.
- Enabling GitHub Pages and choosing a domain.
- Layouts tuned for phones, translations, dark theme.
- Automated browser tests.
