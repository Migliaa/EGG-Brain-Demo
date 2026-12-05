# Plan: M6 — Signal Pipeline Inspector

## Approach

A second view inside `app/`, switched from the header, on the same state, reducer and view model as
the Story View. Three SVG charts drawn by hand in ES modules share one time domain, one playhead and
one hover position. Scales, trace decimation, zoom limits and everything the charts say are pure
functions in `app/js/logic/`; `app/js/ui/` paints them and turns pointer and key events into actions.

## Facts on the committed data that shape the design

- The released recordings were already cleaned by their authors, so `raw` and `filtered` look alike:
  the removed component (`raw − filtered`) has an RMS of 0.8–6.0 µV, 10–27% of the raw RMS, and at
  least 98% of its power lies below 1.5 Hz. What the filter visibly does here is remove slow drift,
  most on `Subject01` `Pz` (up to 35 µV).
- The preview is sampled at 50 Hz: nothing above 25 Hz can be shown, so neither the 40 Hz edge nor
  the 50 Hz notch is visible in the charts.
- Artifact flags are computed over 19 channels. No session flags `Fz`; `Subject01` flags 14 windows,
  10 of them naming `Pz`, so a flagged window often has a quiet trace on the shown channel.
- On `Subject01` `Pz`, two windows that name `Pz` (indices 3 and 4) stay within 150 µV in the 50 Hz
  preview: the browser must read the flags from `metrics.json` and never recompute them.
- Workload and engagement are session scores from regional band power, not from `Fz` or `Pz` alone.
- Windows are 10 s long and 5 s apart. A transition cites windows on both sides of 60 s and its
  `peak_value` is a mean shift, not the Z of any window.
- Only workload peaks (above +2) and engagement drops (below −2) are excursion events; transitions
  use the same threshold in either direction on both metrics.
- Z-scores range from −1.6 to 5.9 on `Subject08`; `Subject05` has no event.

## Decisions

| Topic | Choice |
|---|---|
| Scope | the Inspector only; there is no Trust & Evals drawer, whose scope the M5 fact-check popover covers, and M6 is the last milestone |
| Switch | the disabled header checkbox becomes a two-button control `Story View` / `Pipeline Inspector`; the app opens on the Story View |
| Drawing | SVG built by ES modules, no library, in place of `Plotly.js` |
| Inputs | `metrics.json`, `events.json`, `signal_preview.json` |
| Preview failure | a missing, foreign or malformed preview names its file in the Inspector only; the Story View of that session keeps working |
| Layout | one control bar (sessions, channel, metric, zoom), three stacked charts with one time axis under the last, an overview strip of the 120 s, one readout line; no page scroll from 1280×720 |
| Header and profile | the story fact-check badge and the reader profile selector are not shown in the Inspector; the profile is kept |
| Session control | the same three pills in both views, bound to one state |
| Raw chart | the `raw` trace in µV, labelled `Released signal (already cleaned by the authors)` |
| Filtered chart | the `filtered` trace, with the `raw` trace behind it in a faint line; annotation built from `metrics.processing`: `Zero-phase FIR · band-pass 1–40 Hz · notch 50 Hz · computed at 500 Hz, shown at 50 Hz` |
| Voltage axis | one symmetric range per session and channel, shared by both charts and unchanged by zoom |
| Decimation | per pixel column the minimum and the maximum of its samples, so a spike never disappears |
| Z chart | one horizontal step per window over `[start_s, next start_s)`, the rule that picks the active window in the Story View; hovering outlines the full 10 s of that window on all three charts |
| Z axis | one range per session, wide enough for both metrics and at least −3 to +3 |
| Reference lines | baseline band −1 to +1; dashed lines at ± `detection.z_threshold`, the side with an excursion rule labelled `peak` (workload) or `drop` (engagement), the other unlabelled |
| Events | those of the shown metric: a tinted interval with its name and confidence, overlaps in separate lanes, a dot on each cited window; a transition states its mean shift in words, never as a point |
| Artifact windows | hatched over the same step on all three charts, with no Z step and no line joining the neighbours; traces stay drawn; the readout names the channels over the limit and says whether the shown channel is one |
| Unscorable series | a baseline status `insufficient` or `degenerate` leaves the Z chart empty with the reason |
| Zoom and pan | drag across any chart to zoom to that range; the overview strip shows and drags the visible range; `+`, `−`, arrows and `Reset` do the same from keys and buttons; minimum span 5 s; the wheel is not captured |
| Hover and click | hover shows one crosshair on the three charts and a readout (time, raw µV, filtered µV, window, Z or why none); a click without drag sets the current time and pauses; selecting an event moves to its evidence timestamp |
| Continuity | session, time, profile and selected event survive a view switch; entering the Inspector pauses; a visible range that does not hold the current time moves to hold it, keeping its span |
| Channel, metric, range | kept across view and session switches |
| Opening state | `Fz`, `Workload`, full 120 s |
| Boundary | a line at 60 s on all charts, labelled `recordings joined` |

## Alternatives rejected

- Plotly from a CDN or vendored: an external host breaks P19, and a vendored bundle of several MB
  with its own styling needs a looser content security policy for what three line charts require.
- Canvas: cheaper for dense traces, but 6000 samples reduced to two values per pixel column are
  light in SVG, which keeps text, focus and the existing styles.
- Z points at the window center with a line between them: it reads as a continuous signal, and the
  peak would sit 5 s after the timestamp the story quotes.
- Artifact windows drawn on the Z chart only: the reader could not tell which stretch of trace was
  excluded.
- Wheel zoom with drag pan: it takes the scroll gesture away from the narrow layout and leaves no
  drag for choosing a range.
- Recomputing flags or Z-scores in the browser from the preview: it would disagree with the pipeline.

## Modules and interfaces

```
app/index.html                 header switch, Inspector section
app/css/inspector.css
app/js/logic/session.js        also loads and checks signal_preview.json, failure kept apart
app/js/logic/state.js          adds view, channel, metric, range, hoverS and their actions
app/js/logic/trace.js          time and value scales, min/max columns, ticks
app/js/logic/pipeline.js       pipelineView(session, state): charts, flags, events, readout
app/js/logic/view.js           adds the view switch and the Inspector to the view model
app/js/ui/pipeline.js          controls and overview strip
app/js/ui/charts.js            SVG painting and pointer handling
tests/js/pipeline.test.js
```

No file under `src/` or `data/samples/` changes.

## Steps

1. Write P20 and P21 in `TESTS.md` and their tests, see them fail.
2. Extend loading and state; implement `trace.js` and `pipeline.js`.
3. Build markup, styles, charts, pointer and keyboard handling, header switch.
4. Browser checklist, screenshots, `README.md`, changelog, mutation check.

## Risks

- Pointer handling and SVG painting are checked by hand only.
- On `Subject08` raw and filtered are hard to tell apart; the faint overlay makes the difference
  visible but small, and the data allow no larger one.
- A flagged window covers 10 s of samples while its hatch covers the 5 s step; the outline on hover
  shows the full extent.
- Three charts at 1280×720 leave about 150 px each.

## Open questions

None.
