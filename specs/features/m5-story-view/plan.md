# Plan: M5 — Interactive Story View

## Approach

A static page in `app/`, HTML, CSS, vanilla ES modules and inline SVG, with no build step, replaying
the committed JSON of `data/samples/`. One state (session, profile, time, playing, speed, selected
event) goes through pure functions: a reducer for the actions and a view model that holds everything
the page shows, including every sentence that depends on the data. The DOM layer only paints that
view model and dispatches actions, so synchronization and wording are tested in Node without a
browser.

The page has two blocks: a stage with everything that moves (reader profile, cortical map, event
badge, timeline, session pills) and an inspector for the current moment only, in four numbered
sections. This replaced a first layout with a crowded top bar, a map drawn as slices and every
chapter stacked.

## Facts on the committed data that shape the design

- Every region whose dominant band is alpha has a negative alpha Z in the first task window of
  `Subject08` (parietal −3.95, temporal −4.764): intensity must read the size of the deviation, and a
  plain word for alpha must read its direction.
- `timestamp_s` of an evidence reference is the start of a window: the peak window, or the first
  window after the boundary for a transition.
- The transition of `Subject08` spans 45–75 s, and its first 15 s are rest.
- An artifact flag records a peak-to-peak amplitude above 150 µV on named channels, not its cause.
- The researcher report of `Subject05` checked nothing (all four counts are 0), and no report holds
  a total or a verified count.
- Chapters of `Subject01` leave 60–70 s, 85–90 s and 105–120 s uncovered.

## Decisions

| Topic | Choice |
|---|---|
| Inputs | `metrics.json`, `events.json`, `story.<profile>.json`, `eval_report.<profile>.json` of each session; `signal_preview.json` is left to M6 |
| Active window | the last window with `start_s` ≤ t (index `min(floor(t / 5), 22)`), so every evidence `timestamp_s` shows the window it was taken from; its interval heads the inspector |
| Header | the title, the grounding badge with its popover, and the disabled Pipeline Inspector switch |
| Cortical map | two hemispheres seen from above with the 10–20 electrodes of the four regions; `C3, Cz, C4` are hollow and said to be outside the regions in their tooltip |
| Heat | a blurred glow around the electrodes of a region: color from the band with the largest regional power in `metrics.json`, opacity from the absolute Z of that band, from a visible floor to saturation at 4; the note under the map says it is one value per region |
| Region labels | outside the brain with a leader line. Coach: words and no number. Researcher: band, ▲ or ▼, Z |
| Coach words | below the event threshold `Near rest`; otherwise theta ▲ `High effort`, alpha ▼ `Active focus`, beta ▲ `Active focus`, alpha ▲ `Calm`, theta or beta ▼ `Quieter than rest`; without a score `Unreadable`. They are a convention of the interface |
| Unscored region | no glow and hollow electrodes; a flagged window also veils both hemispheres with a hatch, with no label stamped on the drawing |
| Event badge | under the map: `Signal artifact · skipped` on a flagged window; otherwise `Workload shift` from the evidence time of a transition to its end, else `Peak mental load` or `Engagement drop` inside the event, with `low confidence` when the event has it; empty otherwise |
| Timeline | thin ticks every 5 s, a line over each event interval (stacked on overlap), a hatched step for each flagged window; play, restart, speed and clock above it, session pills below |
| Inspector | window interval and one mark per chapter, then `Baseline & context`, `Observable signal`, `Cognitive interpretation`, `Evidence & limits`; long model prose scrolls inside its panel |
| Context | phase from the playhead and the 60 s boundary; one short line on signal quality, with the clean window counts for `researcher` and for a low quality session (the data quality notice verbatim when the baseline is insufficient); one fixed sentence on the two joined recordings |
| Observable signal | from the current window. Flagged: coach says the signal swung past the accepted limit, without naming a cause; researcher gives the exclusion, the channels over the limit and the limit. A window cited by an event is a sustained change (for a transition, only where the metric is past the threshold on the elevated side, before or after its boundary). A crossing no event cites is brief, with its fading claimed only when the next window is scored and back under the threshold, or, over several windows, not counted. A quiet window says so; when a region (coach) or any regional score (researcher) is past the threshold, the sentence says that too, and it names a session score the window does not have. Researcher also gets both session scores and the cited event values |
| Interpretation | title and narrative of the active chapter as stored, headed `AI summary` and its interval; in a gap, the time of the next chapter |
| Evidence pills | every event of the session. Coach: plain name and interval, the id as a small tag. Researcher: name, region and value in σ rounded to two decimals, the stored value in the tooltip, and a note that a mean shift and a peak are not comparable |
| Selecting | a pill or event line moves to its `timestamp_s`, pauses, outlines the label and electrodes of its `primary_region` and dims the other glows; a chapter mark moves to its `start_s` and pauses; the outline lasts until another seek or play |
| Switching | profile and session switches keep time, play state and speed; a session switch drops the selected event |
| Opening | `Subject08`, `coach`, 00:55, 4x, playing; paused and without transitions under `prefers-reduced-motion` |
| Playback | stops at 120 s; play at the end restarts; `Restart` goes to 00:00 and keeps the play state; scrubbing pauses; changing speed does not |
| Grounding badge | `✓ Verified against data` on a pass; `✕ Failed · N violations`; `Not verified` when the report is missing or names another session or profile |
| Badge popover | `Automated Fact-Check`, one line on what is checked, `N references verified · 0 mismatches` (N sums the four `checked` counts) or `No numeric claims to verify`, the counts above zero, the violations and one line on what is not scored |
| Session without events | the timeline and the evidence section say that no sustained change met the detection rule |
| Model prose | inserted as text, never as markup |
| Interface copy | short sentences written in the interface; the closing line of the evidence section and the sentence on the joined recordings replace the wording of the story notices |
| Loading | all three sessions at startup; a session that fails shows an error naming the file in the stage, whose session pills keep working |
| Serving | any static server at the repository root; the page reads `../data/samples/`. Locally `python -m http.server 8000 --bind 127.0.0.1`, then `/app/`. A root `index.html` redirects to `app/` for GitHub Pages published from `main` |
| Layout | from 1280×720 the page does not scroll: stage about 60%, inspector about 40%; one column below 900 px |
| Visual direction | light and quiet: page `#FAF5F4`, stage `#FFFFFF` with a hairline `#EAE0DE`, ink `#2B2324`, selected controls in blush `#F2E4E1`, no pure black; theta `#6B5CE7`, alpha `#2A9D8F`, beta `#D9822B`, events `#B4566C`; Newsreader for titles and prose, Inter for text, JetBrains Mono for numbers, times and ids |
| Fonts | self-hosted `woff2` with their licence in `app/fonts/`, system fallbacks |
| Session pills | `Subject 08 · Clear Spike` (default), `Subject 05 · Steady`, `Subject 01 · Noisy`, each with the role stated in `data/samples/README.md` as its tooltip |
| JavaScript tests | `node:test` on the logic modules, against synthetic values and the committed JSON; a pytest test runs them, so `pytest -x -q` and the stop hook cover them; CI installs Node 22 |
| Page wiring | checked by hand in a browser against the list in `validation.md` |
| Dependencies | no runtime package; Node 20+ for tests only and the three font families, both added to `specs/tech-stack.md` |

## Alternatives rejected

- Intensity from the signed Z: suppressed alpha would fade the parietal and temporal regions at the
  moment the page is meant to show.
- A coach word from the band alone: alpha would read `Calm` through the whole arithmetic of
  `Subject08`, where it is far below rest.
- `Calm` for any region near rest: it would call a state during arithmetic what is only the absence
  of a crossing.
- One quiet sentence for every window without a crossing: at the opening moment frontal beta of
  `Subject08` is far below rest, so `no region exceeds the threshold` would be false.
- The transition badge over its whole interval: it would announce a shift during rest.
- One score per electrode in the map: `events.json` holds scores per region only.
- Window nearest in time to its center: selecting the evidence at 105 s would show 100–110 s, which
  does not hold the quoted 5.915.
- A badge reading `N/N verified`: the reports have no such pair, and it would read `0/0`.
- Playwright smoke test: it would cover the wiring, at the price of a dependency and a browser
  download on both CI systems for one page.
- A Pages workflow assembling `app/` and `data/samples/`: it publishes less of the repository, but
  gives local and deployed pages different layouts and adds a pipeline to maintain.
- Copying the JSON into `app/`: two copies that can drift.

## Modules and interfaces

```
index.html                    redirect to app/
app/index.html                page and brain drawing
app/package.json              {"type": "module"}, for Node only
app/css/story.css
app/fonts/
app/js/logic/session.js       loading, window and region readings, artifact steps, badge
app/js/logic/state.js         initialState(reducedMotion), reduce(state, action)
app/js/logic/words.js         names, labels and tooltips of each profile
app/js/logic/signal.js        observableSignal(session, profile, index)
app/js/logic/inspector.js     the four sections and the events as pills
app/js/logic/view.js          viewModel(sessions, state)
app/js/ui/                    topbar.js, brain.js, timeline.js, inspector.js, dom.js, main.js
tests/js/*.test.js            tests named test_*
tests/test_javascript_suite.py
scripts/check_tests_map.py    also reads the JavaScript test names
.github/workflows/ci.yml      Node setup
```

No Python application code, contract or committed artifact changes.

## Steps

1. Extend the map check to JavaScript tests, add the pytest runner and Node in CI.
2. Write the logic tests, see them fail, implement `app/js/logic/`.
3. Build markup, styles, cortical map, timeline and inspector.
4. Add the header, grounding popover, error states, fonts and redirect.
5. Run the browser checklist, keep P18–P19 in `TESTS.md`, update `README.md`, `AGENTS.md` (layout,
   Node), `specs/tech-stack.md` and `specs/roadmap.md` (compact grounding badge in M5, full drawer
   still in M6).

## Risks

- Page wiring is not covered by CI, so a DOM regression is seen only by hand.
- The coach words and the sentences of the observable signal are written in the interface: no
  grounding report covers them, and tests pin their rule, not that a reader draws no more from them.
- The popover names meaning and direction as unchecked in one short line, without the fuller list of
  the mission and `data/samples/README.md` (register, over-interpretation).
- A report that checked nothing carries the same badge as one that checked many references; the
  popover tells them apart.
- A glow around electrodes can suggest a spatial detail that four regional scores do not have.
- The active window looks up to 10 s ahead of the playhead, and at 00:55 already includes 5 s of
  task.
- On some Windows machines `python -m http.server` serves `.js` with a type that browsers refuse for
  modules; the README gives the fix if it happens.
- Publishing from the root of `main` makes every committed file reachable on the site; the
  repository holds no secret, and enabling Pages stays a manual step after merge.
- `Subject 05 · Steady` can be read as no change at all, while the session has a modest rise without
  a sustained event; the tooltip says so.

## Open questions

None beyond the approval of the decisions above.
