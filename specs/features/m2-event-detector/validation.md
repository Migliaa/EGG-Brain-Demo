# Validation: M2 — Event and anomaly detector

All tests run offline on synthetic `Metrics` built in memory or on the committed JSON.
`ruff check .`, `ruff format --check .`, `mypy` and `pytest -x -q` pass locally and in CI on Ubuntu
and Windows.

| Requirement | Check (test name, command or artifact) | Expected result |
|---|---|---|
| R1 | `test_baseline_uses_only_clean_rest_windows` | statistics match hand-computed log mean and sample deviation; changing a flagged, transition or task window leaves them unchanged |
| | `test_scores_are_log_z_scores_and_null_on_flagged_windows` | hand-computed Z for workload, engagement and regional series; every Z of a flagged window is `null` |
| | `test_too_few_clean_rest_windows_yield_no_scores` | 3 clean rest windows give `insufficient_baseline`, null statistics and Z and no events; 4 give scores |
| | `test_series_without_variance_is_degenerate` | a constant rest series has status `degenerate`, null Z and no events; the other series keep theirs |
| | `test_session_with_many_flagged_windows_is_low_quality` | 7 clean windows in rest, or in task, give `low_quality`; 8 in both give `ok` |
| R2 | `test_consecutive_windows_beyond_threshold_form_one_event` | a run of 2 or more gives one event with its interval, evidence windows and peak; one window gives none; Z exactly 2 counts |
| | `test_engagement_drop_is_detected` | a sustained Z ≤ -2 gives an `engagement_drop` with the lowest Z and signed threshold |
| | `test_flagged_windows_never_support_an_event` | an excursion in flagged windows gives no event, and a flagged window splits a run without being bridged |
| | `test_state_transition_needs_two_clean_windows_on_each_side` | a step gives one transition at the boundary with the largest shift, also on the way back; a flagged window in either pair, or noise that does not cross the threshold, gives none |
| | `test_primary_region_follows_the_largest_move` | frontal theta rise and parietal alpha fall each win in turn; an engagement drop names the region falling most |
| | `test_confidence_follows_quality_and_strength` | `high`, `medium` and `low` at their boundaries |
| | `test_schema_refuses_events_on_unusable_windows` | an event citing a flagged or unscored window, a Z on a flagged window and an event under `insufficient_baseline` fail validation |
| | `test_invalid_metrics_write_no_events` | a `metrics.json` that fails the schema exits 1 with a message and leaves the previous `events.json` |
| R3 | `test_committed_events_are_reproduced_from_committed_metrics` | for the three sessions, two command-line runs in separate processes with different hash seeds give bytes equal to the committed `events.json` |
| | `test_demo_sessions_show_their_declared_behaviour` | `Subject08` is `ok` with a workload peak 60–120 s and a transition at 60 s; `Subject05` is `ok` with no event; `Subject01` is `low_quality` with at least one event, all `low` |
| | `git diff --stat origin/main -- data/samples/*/metrics.json data/samples/*/signal_preview.json src/signal_core` | empty |
