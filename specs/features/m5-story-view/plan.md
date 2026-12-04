# Plan: M5 — Interactive Story View

## Approach

A static page in `app/`, HTML, CSS, vanilla ES modules and inline SVG, with no build step, replaying
the committed JSON of `data/samples/`. One state (session, profile, time, playing, speed, selected
event) goes through pure functions: a reducer for the actions and a view model that holds everything
the page shows. The DOM layer only paints that view model and dispatches actions, so synchronization
is tested in Node without a browser.

## Facts on the committed data that shape the design

- Every region whose dominant band is alpha has a negative alpha Z in the first task window of
  `Subject08` (parietal −3.95, temporal −4.764): intensity must read the size of the deviation.
- `timestamp_s` of an evidence reference is the start of a window: the peak window, or the first
  window after the boundary for a transition.
- The researcher report of `Subject05` checked nothing (all four counts are 0), and no report holds
  a total or a verified count.
- Chapters of `Subject01` leave 60–70 s, 85–90 s and 105–120 s uncovered.
- Event ids are `evt-001`; the page shows them as stored.

## Decisions

| Topic | Choice |
|---|---|
| Inputs | `metrics.json`, `events.json`, `story.<profile>.json`, `eval_report.<profile>.json` of each session; `signal_preview.json` is left to M6 |
| Active window | the last window with `start_s` ≤ t (index `min(floor(t / 5), 22)`), so every evidence `timestamp_s` shows the window it was taken from; the interval shown is printed under the map |
| Map color | the band with the largest regional power of the active window in `metrics.json` |
| Map intensity | opacity and glow grow with the absolute Z of that band (`events.json`), from a visible floor to saturation at 4; the sign is shown per region as ▲ above rest or ▼ below rest, explained in the legend |
| Unscored region | a flagged window, or a null Z, is grey with diagonal hatching and says why; it has no color, opacity or sign |
| Central strip | drawn neutral and labelled as outside the four regions |
| Timeline artifact bands | each flagged window hatches its own 5 s step (the last one up to 120 s), so the band shows exactly when the map is hatched |
| Events on the timeline | one marker per event over its interval, stacked when intervals overlap |
| Active chapter | `start_s` ≤ t < `end_s`, with 120 s belonging to a chapter ending there; none in a gap |
| Evidence pill | id, interval and primary region from `events.json`, value from the story, labelled by `value_kind` (`peak Z` or `mean Z shift`) |
| Selecting | a pill or event marker moves to its `timestamp_s`, pauses and outlines its `primary_region`; a chapter moves to its `start_s` and pauses; the outline lasts until another seek or play |
| Switching | profile and session switches keep time, play state and speed; a session switch drops the selected event |
| Opening | `Subject08`, `coach`, 00:55, 4x, playing; paused and without transitions under `prefers-reduced-motion` |
| Playback | stops at 120 s; play at the end restarts; `Restart` goes to 00:00 and keeps the play state; scrubbing pauses; changing speed does not |
| Grounding badge | `✓ Grounded · N checks`, where N sums the four `checked` counts; `✓ Grounded · nothing to check` when N is 0; `✕ Failed · N violations`; `Not verified` when the report is missing or names another session or profile |
| Badge popover | the four counts, the violations and one sentence on what a pass does not cover (meaning, register, direction of a change, over-interpretation) |
| Notices and quality | the story notices are printed verbatim; `data_quality` is a banner above the chapters |
| Session without events | the timeline and the story say that no sustained change met the detection rule |
| Model prose | inserted as text, never as markup |
| Loading | all three sessions at startup; a session that fails shows an error naming the file, the others keep working |
| Serving | any static server at the repository root; the page reads `../data/samples/`. Locally `python -m http.server 8000`, then `/app/`. A root `index.html` redirects to `app/` for GitHub Pages published from `main` |
| Layout | on desktop from 1280×720: top bar, map about 45% and story about 55% with its own scrolling, fixed timeline bar; one column below 900 px |
| Visual direction | light and editorial: page `#FAF5F4`, cards `#FFFFFF` with border `#ECE1DF`, text `#1E1B1A` and `#6B6260`; theta `#6B5CE7`, alpha `#2A9D8F`, beta `#D9822B`, unscored `#D8D0CE`; Newsreader for titles, Inter for text, JetBrains Mono for numbers, times and ids |
| Fonts | self-hosted `woff2` with their licence in `app/fonts/`, system fallbacks |
| Session pills | `Subject 08 · Clear Spike` (default), `Subject 05 · Steady Baseline`, `Subject 01 · Noisy Signal`, each with the role stated in `data/samples/README.md` as its tooltip |
| Pipeline Inspector | a disabled switch labelled as coming later |
| JavaScript tests | `node:test` on the logic modules, against synthetic values and the committed JSON; a pytest test runs them, so `pytest -x -q` and the stop hook cover them; CI installs Node 22 |
| Page wiring | checked by hand in a browser against the list in `validation.md` |
| Dependencies | no runtime package; Node 20+ for tests only and the three font families, both added to `specs/tech-stack.md` |

## Alternatives rejected

- Intensity from the signed Z: suppressed alpha would fade the parietal and temporal regions at the
  moment the page is meant to show.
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
app/index.html
app/package.json              {"type": "module"}, for Node only
app/css/story.css
app/fonts/
app/js/logic/session.js       loadSession(id, readJson), window, region, chapter and badge mapping
app/js/logic/state.js         initialState(reducedMotion), reduce(state, action)
app/js/logic/view.js          viewModel(sessions, state)
app/js/ui/                    topbar.js, brain.js, story.js, timeline.js, main.js
tests/js/*.test.js            tests named test_*
tests/test_javascript_suite.py
scripts/check_tests_map.py    also reads the JavaScript test names
.github/workflows/ci.yml      Node setup
```

No Python application code, contract or committed artifact changes.

## Steps

1. Extend the map check to JavaScript tests, add the pytest runner and Node in CI.
2. Write the logic tests, see them fail, implement `app/js/logic/`.
3. Build markup, styles, cortical map, story card and timeline.
4. Add the top bar, grounding popover, error states, fonts and redirect.
5. Run the browser checklist, add P18–P19 to `TESTS.md`, update `README.md`, `AGENTS.md` (layout,
   Node), `specs/tech-stack.md` and `specs/roadmap.md` (compact grounding badge in M5, full drawer
   still in M6).

## Risks

- Page wiring is not covered by CI, so a DOM regression is seen only by hand.
- The active window looks up to 10 s ahead of the playhead, and at 00:55 already includes 5 s of
  task.
- On some Windows machines `python -m http.server` serves `.js` with a type that browsers refuse for
  modules; the README gives the fix if it happens.
- Publishing from the root of `main` makes every committed file reachable on the site; the
  repository holds no secret, and enabling Pages stays a manual step after merge.
- `Subject 05 · Steady Baseline` can be read as no change at all, while the session has a modest
  rise without a sustained event; the tooltip says so.

## Open questions

None beyond the approval of the decisions above.
