# Validation: M5 — Interactive Story View

All tests run offline, without credentials. `ruff check .`, `ruff format --check .`, `mypy` and
`pytest -x -q` pass locally and in CI on Ubuntu and Windows. `test_javascript_suite_passes` runs the
JavaScript tests and fails when Node is missing.

| Requirement | Check (test name, command or artifact) | Expected result |
|---|---|---|
| R1 | `test_active_window_follows_the_time` | boundaries at 0, 4.9, 5, 119.9 and 120 s; every evidence `timestamp_s` of the six stories resolves to the window starting there |
| | `test_map_shows_dominant_band_and_size_of_its_z` | hand-made values: strongest band per region, opacity from the absolute Z with floor and saturation, sign above or below rest |
| | `test_unscored_region_is_never_shown_as_zero` | a flagged window or null Z has no band, opacity or sign; a Z of 0 keeps its color; the timeline steps match the flagged windows |
| | `test_chapters_and_evidence_follow_the_time` | chapter boundaries, 120 s, the stated gaps of `Subject01`, pill names of both profiles, evidence active inside its event interval |
| | `test_event_badge_appears_only_at_notable_moments` | nothing during rest and on `Subject05`; shift from 60 s, peak from 75 s; artifact on flagged windows; low confidence said |
| | `test_selecting_a_reference_moves_timeline_and_map` | a pill or event line gives its time, pause and outlined region; a chapter gives its start; the next seek or play drops the outline |
| | `test_profile_switch_keeps_the_moment` | time, play state, speed and selection unchanged; a session switch keeps all but the selection |
| | `test_playback_starts_before_the_task_and_yields_to_the_reader` | `Subject08`, `coach`, 55 s, 4x, playing; paused under reduced motion; 4 s of session per second; scrubbing pauses; stop at 120 s, play there restarts, `Restart` goes to 0 |
| R2 | `test_every_demo_session_replays_from_committed_files` | three sessions and two profiles build a view at every window; only files under `data/samples/` are read |
| | `test_a_session_that_fails_names_its_file_and_spares_the_others` | a missing, foreign, truncated or inconsistent file is named; the other sessions load |
| | `test_sessions_without_events_or_of_low_quality_say_so` | `Subject05` has no event and states it; `Subject01` says its recording is noisy with its clean window counts, over 14 hatched steps |
| | `test_coach_labels_say_the_state_in_words_without_numbers` | the word of each band and direction, `Near rest` below 2, no number or sign in coach labels of any window |
| | `test_observable_signal_says_why_a_window_reads_as_it_does` | the sentences of artifact, quiet, brief, longer and sustained windows; fading, quiet regions and rest are claimed only where the data show them; a return to baseline is sustained only on its elevated side |
| | `test_badge_claims_no_more_than_the_report` | a pass with the summed references and no zero row, nothing to verify, failure with violations; a missing or mismatched report is never a pass |
| | `test_site_loads_nothing_from_other_hosts` | no script, style, font, image or fetch in `app/` points to another host |
| | `python -m http.server 8000 --bind 127.0.0.1`, then `/app/`, in a browser; screenshots in the PR | at 1280×720 and 1440×900 neither the page, the stage nor the inspector scrolls, and no width overflows; the three sessions and two profiles replay; 60 s is reached within 2 s of opening; map transitions, tooltips on hover and keyboard focus, popover and pills work; reduced motion starts paused; no console error |
| | `git diff --stat origin/main -- src data/samples` | empty |
