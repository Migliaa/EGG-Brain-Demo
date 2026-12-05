# Validation: M6 — Signal Pipeline Inspector

All tests run offline, without credentials. `ruff check .`, `ruff format --check .`, `mypy` and
`pytest -x -q` pass locally and in CI on Ubuntu and Windows.

| Requirement | Check (test name, command or artifact) | Expected result |
|---|---|---|
| R1 | `test_charts_share_one_time_range` | after zoom, pan, reset, channel and metric changes the three charts and the overview map the same instants to the same positions; the range stays within 0–120 s with a span of at least 5 s |
| | `test_traces_keep_every_extreme_at_any_zoom` | hand-made samples: a single spike survives full view and zoom; both voltage charts share a range that zoom does not change |
| | `test_z_chart_shows_baseline_thresholds_and_events` | band ±1, lines at ±2 from the file, the labelled side per metric; on `Subject08` the cited windows and intervals of both events, a transition stated as a shift; none on `Subject05` or on engagement |
| | `test_flagged_window_is_never_a_score` | no step, no joining line and a hatch on all charts; `Subject01` has 14, with the channels of `metrics.json`; a Z of 0 is drawn; an unscorable series states why |
| | `test_hover_reads_the_three_charts_at_one_instant` | raw and filtered sample and window at 0, 59.98, 60 and 120 s; no score said with its reason |
| R2 | `test_switching_view_keeps_session_and_time` | time, session, profile and event kept both ways; entering pauses; the range moves to hold the time; a click on a chart and an event selection give the Story View that moment and its evidence |
| | `test_every_demo_session_feeds_the_inspector` | three sessions, two channels and two metrics build a view, reading only files under `data/samples/` |
| | `test_unreadable_preview_spares_the_story` | missing, foreign, short or non-numeric preview is named in the Inspector; the Story View of that session still builds |
| | `test_site_loads_nothing_from_other_hosts` (P19) | unchanged and passing with the new files |
| | `python -m http.server 8000 --bind 127.0.0.1`, then `/app/`, in a browser; screenshots in the PR | at 1280×720 and 1440×900 no page scroll and no horizontal overflow in either view; drag zoom, overview drag, buttons, keys, hover, click and the switch work on the three sessions; the filter annotation and the `recordings joined` line are legible; no console error |
| | `git diff --stat origin/main -- src data/samples` | empty |
