# Tests

Run: `pytest -x -q` · Map check: `python scripts/check_tests_map.py`

Every test must be named in this file under the property it checks, and every name here must
exist in the code; the test suite verifies both. A property is a sentence about behavior that
must stay true, written before the tests that check it. Put a test under an existing property when
one covers it; `AGENTS.md` ("Properties and requirements") says what deserves a new one.

## Properties

### P1 — Forbidden Git commands are refused in the covered forms, and a worktree started from a wrong base is reported

All these tests use throwaway repositories.

- `test_guard_blocks_creation_from_feature_branch` — no explicit base on a feature branch, also after an unsure switch *(edge)*
- `test_guard_blocks_another_base_while_on_main` — a named base other than `main` *(edge)*
- `test_guard_allows_creation_from_main` — no base named while on `main`
- `test_guard_allows_main_as_explicit_base` — `main` or `origin/main` named from a feature branch
- `test_guard_blocks_commit_on_main` — also behind prefixes and after an unsure switch *(edge)*
- `test_guard_blocks_commit_on_master` — `master` is protected too
- `test_guard_blocks_other_commits_on_main` — merge, revert and cherry-pick *(edge)*
- `test_guard_allows_updates_of_main_without_commit` — pull, fast-forward and aborts *(edge)*
- `test_guard_allows_other_commits_on_a_feature` — merge and cherry-pick elsewhere
- `test_guard_blocks_push_from_main` — no branch named while on `main` *(edge)*
- `test_guard_blocks_push_naming_main` — every way of naming it as destination *(edge)*
- `test_guard_blocks_force_push_to_main` — force options and a `+` before the branch
- `test_guard_blocks_hard_reset` — also shortened, chained or split over lines *(edge)*
- `test_guard_blocks_forced_clean` — any forced clean
- `test_guard_allows_safe_commands` — look-alikes, quoted text and heredocs pass *(edge)*
- `test_guard_follows_directory_changes` — the branch is read where Git will run
- `test_guard_reads_the_branch_of_the_target_directory` — a feature folder entered from `main`
- `test_guard_keeps_the_old_branch_after_an_unchained_cd` — the move may have failed *(edge)*
- `test_guard_looks_inside_nested_shells` — another shell, `eval` and quoted substitutions *(edge)*
- `test_guard_looks_inside_powershell_expressions` — the PowerShell forms of the same *(edge)*
- `test_guard_keeps_the_simulated_branch_in_a_nested_shell` — an earlier switch still counts
- `test_guard_looks_past_timeout` — Git started through `timeout` or `xargs` *(edge)*
- `test_guard_expands_configured_aliases` — plain, shell and chained aliases *(edge)*
- `test_guard_stops_on_a_recursive_alias` — an alias naming itself ends the check *(edge)*
- `test_guard_blocks_inline_aliases` — an alias defined in the command itself
- `test_guard_is_not_blinded_by_comments` — apostrophes and `#` do not hide later commands *(edge)*
- `test_guard_ignores_comments` — commented text blocks nothing *(edge)*
- `test_guard_sees_comments_after_an_escaped_quote` — an escaped quote opens no text *(edge)*
- `test_guard_reads_powershell_block_comments` — hidden and commented commands *(edge)*
- `test_guard_checks_powershell_commands` — PowerShell syntax and paths
- `test_guard_ignores_powershell_here_strings` — their text is not run *(edge)*
- `test_guard_checks_assigned_powershell_output` — output kept in a variable *(edge)*
- `test_guard_blocks_unreadable_git_commands` — unbalanced quotes are refused *(edge)*
- `test_guard_allows_unreadable_commands_without_git` — other commands pass *(edge)*
- `test_guard_allows_payload_without_command` — input without a command blocks nothing *(edge)*
- `test_worktree_check_warns_about_branch_from_a_feature` — created from another branch
- `test_worktree_check_warns_about_existing_stacked_branch` — no creation record *(edge)*
- `test_worktree_check_warns_about_detached_commit_off_main` — no branch, commit not on `main`
- `test_worktree_check_warns_when_main_is_missing` — nothing to compare with *(edge)*
- `test_worktree_check_accepts_branch_from_main` — local or remote `main`
- `test_worktree_check_accepts_branch_after_main_moves` — a newer `main` raises no warning *(edge)*
- `test_worktree_check_accepts_a_branch_with_a_child` — a branch created from it raises none *(edge)*
- `test_worktree_check_accepts_main_itself` — a detached `main`
- `test_worktree_check_accepts_own_remote_branch` — resuming its own pushed work *(edge)*
- `test_worktree_check_is_silent_in_main_checkout` — only linked worktrees are checked
- `test_worktree_check_is_silent_outside_a_repository` — no repository, no output *(edge)*

### P2 — Application code under `src/` cannot be edited on `main`, without the constitution, or without one complete feature spec

- `test_src_edit_is_allowed_with_constitution_and_a_complete_spec` — all conditions met
- `test_src_edit_is_blocked_on_main` — the protected branch
- `test_src_edit_is_blocked_without_constitution` — a missing constitution file *(edge)*
- `test_src_edit_is_blocked_with_an_incomplete_spec` — any one of the three files missing *(edge)*
- `test_templates_do_not_count_as_a_feature_spec` — copies in `specs/templates/` unlock nothing *(edge)*
- `test_edits_outside_src_are_never_blocked` — documentation and tests stay editable
- `test_payload_without_a_path_blocks_nothing` — input without a file path *(edge)*

### P3 — Every edited Python file is linted, type-checked and screened for forbidden comments, comment density and `sleep()`

- `test_clean_module_passes` — a conforming module
- `test_forbidden_comment_is_blocked` — `noqa`, `type: ignore`, `pyright: ignore`, hack, temporary *(edge)*
- `test_comment_density_above_the_limit_is_blocked` — more than 5% of lines
- `test_sleep_is_blocked` — waiting by sleeping
- `test_type_error_is_blocked` — mypy failure
- `test_lint_error_is_blocked` — ruff failure
- `test_other_file_types_are_ignored` — Markdown is not screened *(edge)*

### P4 — The agent cannot stop with uncommitted changes in the active checkout while its tests fail

- `test_stop_is_allowed_with_a_clean_tree` — nothing changed, nothing run
- `test_stop_is_blocked_by_a_failing_test_in_a_dirty_tree` — the failure is reported
- `test_stop_is_allowed_when_tests_pass_in_a_dirty_tree` — green tests
- `test_stop_does_not_loop_when_the_hook_is_already_active` — a second stop attempt passes *(edge)*
- `test_stop_checks_the_worktree_named_by_the_payload` — a red worktree blocks, whatever the project directory
- `test_stop_ignores_the_project_directory_when_the_worktree_is_green` — another checkout's failures do not block
- `test_stop_runs_the_whole_checkout_from_a_subdirectory` — tests outside the current folder still run *(edge)*
- `test_stop_falls_back_to_the_project_outside_a_repository` — a folder without Git does not skip the check *(edge)*
- `test_stop_falls_back_to_the_project_when_the_directory_is_gone` — a removed worktree does not crash the hook *(edge)*
- `test_stop_never_runs_the_tests_of_another_repository` — only checkouts of the project are tested *(edge)*
- `test_stop_checks_a_worktree_with_a_non_ascii_path` — accented paths are read as UTF-8 *(edge)*

### P5 — Every registered hook runs with the virtualenv of its checkout, on Windows and POSIX layouts

- `test_hooks_run_in_a_worktree_without_its_own_venv` — falls back to the main checkout's `.venv`
- `test_hooks_prefer_the_venv_of_their_checkout` — a worktree's own `.venv` wins
- `test_hooks_report_a_missing_venv` — a clear message instead of a silent skip *(edge)*
- `test_registered_hooks_exist` — every entry in `settings.json` points to a script

### P6 — `TESTS.md` and the test suite name the same tests

- `test_map_names_every_test` — no test missing, none stale, none defined twice
- `test_map_check_reads_first_capture_group` — the patterns of the check can be changed
- `test_map_check_reads_javascript_tests` — a `node:test` case is a test of the suite

### P7 — A PhysioNet `.edf` pair loads into the same filtered 120 s session every time, with 10–20 channel names normalized and each window flagged for artifacts by a fixed rule

- `test_loader_normalizes_channel_names_into_canonical_order` — any case and file order, extra channels dropped
- `test_session_joins_last_minute_of_rest_with_first_minute_of_task` — marked samples show both segments
- `test_loader_rejects_unusable_recordings` — missing or double channel, wrong rate, short segment *(edge)*
- `test_loader_rejects_a_required_channel_recorded_at_another_rate` — a slower channel is not upsampled *(edge)*
- `test_session_rejects_files_not_named_after_its_subject` — another subject or swapped files *(edge)*
- `test_filter_keeps_alpha_and_removes_drift_and_line_noise` — 10 Hz kept, 0.2 Hz and 50 Hz removed
- `test_artifact_window_is_flagged_with_its_channels` — above 150 µV peak-to-peak, not at it *(edge)*

### P8 — The session is exported as schema-validated `metrics.json` and `signal_preview.json`, or not at all

- `test_metrics_cover_the_session_in_23_windows` — window starts and conditions
- `test_band_power_matches_known_sinusoids` — each sinusoid lands in its band with its power
- `test_band_edge_frequency_belongs_to_the_upper_band` — a sinusoid at 8 Hz counts as alpha *(edge)*
- `test_regional_ratios_ignore_central_channels` — hand-computed regions, workload and engagement
- `test_preview_holds_fz_and_pz_at_50_hz` — four traces, no aliasing, drift only in raw
- `test_invalid_values_write_no_artifacts` — a flat channel leaves no file *(edge)*
- `test_failed_publication_keeps_the_previous_artifacts` — a file that cannot be replaced *(edge)*
- `test_committed_samples_match_the_schemas` — the three demo sessions in `data/samples/`

### P9 — The same input produces byte-for-byte the same JSON artifacts

- `test_separate_runs_write_identical_bytes` — other process, hash seed and input folder

### P10 — Every Z-score is measured against the subject's own clean rest windows, and a baseline that cannot support it yields a stated status instead of a number

- `test_baseline_uses_only_clean_rest_windows` — flagged, transition and task windows do not move the statistics
- `test_scores_are_log_z_scores_and_null_on_flagged_windows` — workload, engagement and regions, on the log scale
- `test_too_few_clean_rest_windows_yield_no_scores` — 3 clean rest windows against 4 *(edge)*
- `test_series_without_variance_is_degenerate` — a constant series has no score, the others keep theirs *(edge)*
- `test_session_with_many_flagged_windows_is_low_quality` — 7 clean windows in rest or task against 8 *(edge)*

### P11 — Events come only from sustained clean windows crossing a fixed threshold, so an artifact is never promoted to an event

- `test_consecutive_windows_beyond_threshold_form_one_event` — one window is not enough, Z exactly 2 counts *(edge)*
- `test_engagement_drop_is_detected` — a sustained fall
- `test_flagged_windows_never_support_an_event` — an excursion in flagged windows, and a run split by one *(edge)*
- `test_state_transition_needs_two_clean_windows_on_each_side` — step, return, session ends, flagged or noisy pairs *(edge)*
- `test_primary_region_follows_the_largest_move` — each workload region wins in turn, ties, downward moves
- `test_confidence_follows_quality_and_strength` — the three levels at their boundaries *(edge)*
- `test_events_are_numbered_in_time_order` — start, then type, then metric
- `test_schema_refuses_events_on_unusable_windows` — flagged, unscored or missing windows, no baseline *(edge)*
- `test_invalid_metrics_write_no_events` — a broken or missing `metrics.json` keeps the previous file *(edge)*
- `test_failed_publication_keeps_the_previous_events` — a rename that fails leaves nothing staged *(edge)*

### P12 — The committed `events.json` of the three demo sessions is byte for byte what the detector produces from their committed `metrics.json`

- `test_committed_events_are_reproduced_from_committed_metrics` — two processes with other hash seeds
- `test_demo_sessions_show_their_declared_behaviour` — a clear rise, no event, and a low-quality session

### P13 — A story is built from `events.json` alone and cites exactly the events of that file, or it is not published

The model is replaced by a stub or a fake SDK client, so no test needs the network.

- `test_story_is_built_from_events_json_alone` — a folder holding only that file yields both stories
- `test_one_profile_can_be_requested` — only the asked file is written
- `test_evidence_refs_are_copied_from_events` — hand-computed time, value and kind of a transition, peak and drop
- `test_peak_value_absent_from_its_windows_is_refused` — inconsistent events yield no story *(edge)*
- `test_model_request_holds_no_window_series` — no Z series, baseline statistics or regional scores are sent
- `test_draft_departing_from_the_plan_is_refused` — wrong chapters, empty or long text, foreign event, clinical word *(edge)*
- `test_draft_at_the_limits_is_accepted` — 80 and 900 characters, an event named in its own chapter *(edge)*
- `test_story_departing_from_its_events_is_refused` — a stored story with altered evidence, notice, hash or prose
- `test_story_schema_refuses_impossible_stories` — overlapping or disordered chapters, doubled event, wrong notices *(edge)*
- `test_failed_generation_keeps_the_previous_stories` — bad input, model error, second profile or rename failing *(edge)*
- `test_failed_first_publication_leaves_no_story` — nothing to restore, nothing left *(edge)*
- `test_failed_restore_keeps_the_previous_stories_on_disk` — disk full during publication and restore *(edge)*
- `test_unusable_model_reply_is_an_error` — refusal, filter, truncation, other content, API and network errors *(edge)*
- `test_usable_reply_records_the_served_model` — the model named by the service is kept
- `test_model_is_asked_for_a_strict_schema` — deployment, strict schema, no sampling parameter
- `test_connection_settings_come_from_the_environment` — a missing or blank variable is named *(edge)*
- `test_env_file_replaces_inherited_connection_settings` — a line missing from `.env` is not borrowed from the machine *(edge)*
- `test_environment_is_used_without_an_env_file` — as in CI
- `test_client_ignores_the_organization_and_project_of_the_machine` — the SDK would take them from other variables *(edge)*
- `test_headers_injected_by_the_machine_stop_the_run` — they could replace the key *(edge)*
- `test_unusable_connection_setting_is_refused_by_name` — not an `https` resource URL, non-ASCII key *(edge)*
- `test_client_targets_the_v1_api_of_the_endpoint` — with or without a trailing slash or the `/openai/v1` path copied from the portal *(edge)*
- `test_connection_settings_never_reach_messages_or_stories` — marker values stay out, also when the service echoes them *(edge)*

### P14 — Both reader profiles tell the same chapters and evidence in their own register, and a session without events or of low quality is told as such

- `test_profiles_share_chapters_and_evidence` — the stories differ only in profile and prose
- `test_each_profile_sends_its_own_register` — same brief and shared rules, own register
- `test_overlapping_events_are_told_as_one_chapter` — a transition is marked as part of its peak
- `test_touching_or_separate_events_do_not_merge` — a shared endpoint is no overlap *(edge)*
- `test_opening_chapter_ends_where_an_early_episode_starts` — no empty opening chapter *(edge)*
- `test_opening_chapter_never_reaches_past_the_rest_segment` — a first event at 70 s leaves a gap
- `test_an_event_inside_a_longer_one_does_not_end_the_episode` — a later overlap with the longer one still counts *(edge)*
- `test_only_a_matching_excursion_absorbs_a_transition` — another metric, direction or window stays separate *(edge)*
- `test_session_without_events_gets_chapters_without_evidence` — rest and task, with crossings and flagged windows marked
- `test_window_cited_by_an_event_is_not_a_crossing_without_event` — also a Z just below 2 *(edge)*
- `test_a_crossing_marks_only_the_chapters_it_shares_time_with` — a rest crossing leaves the task unmarked
- `test_a_sustained_rise_the_rule_ignores_is_not_called_brief` — a long engagement rise *(edge)*
- `test_session_that_is_not_ok_carries_a_reliability_notice` — clean window counts in the notice; none when `ok`

### P15 — The six committed demo stories are valid against the schema and against the committed `events.json` they were generated from

- `test_committed_stories_match_their_events` — evidence, notices, source hash and current prompt version
- `test_demo_stories_show_their_declared_behaviour` — one shift, no event, and a low-quality session

### P16 — The grounding gate passes a story anchored to its `events.json` and fails any story that introduces a number, timestamp or `event_id` that file does not support, or breaks a story rule

- `test_anchored_story_passes_the_gate` — quoted facts pass, with hand-counted mentions
- `test_supported_notations_pass_the_gate` — `2` for `2.0`, ranges, unit spellings, harmless words *(edge)*
- `test_a_negative_value_passes_with_any_minus_sign` — hyphen, dashes, spaced minus or the word *(edge)*
- `test_the_session_facts_are_supported_in_every_chapter` — each session time, threshold and count
- `test_unsupported_value_fails_the_gate` — invented, rounded, sign-flipped or foreign, in title or narrative
- `test_a_sign_dropped_from_a_negative_value_fails_the_gate` — a fall quoted without its minus *(edge)*
- `test_a_detection_setting_outside_the_facts_fails_the_gate` — minimum window counts are not facts *(edge)*
- `test_unsupported_timestamp_fails_the_gate` — another chapter or none, either end of a range, a value as time
- `test_foreign_event_id_fails_the_gate` — unknown or of another chapter, in any letter case
- `test_an_event_id_with_a_tail_fails_the_gate` — a cited id followed by letters or more digits *(edge)*
- `test_unsupported_expression_fails_the_gate` — percentage, other unit, spelled-out number, magnitude, channel
- `test_a_percentage_or_multiplier_apart_from_its_number_fails_the_gate` — word, sign or `×` alone *(edge)*
- `test_a_refused_expression_stays_refused_at_the_start_of_a_range` — a percentage is not read as a time *(edge)*
- `test_broken_story_rule_fails_the_gate` — source hash, evidence, notice, interval or clinical term
- `test_altered_chapter_cannot_widen_its_own_facts` — a stretched, unplanned or re-evidenced chapter *(edge)*

### P17 — Each of the six demo stories has a schema-validated `eval_report.<profile>.json` that anyone can reproduce byte for byte, offline, from the committed events and story

- `test_committed_reports_are_reproduced_from_committed_artifacts` — two processes, other hash seeds, all `pass`
- `test_report_schema_refuses_contradictory_reports` — verdict against violations, location against kind *(edge)*
- `test_evals_load_no_model_or_settings_library` — neither the model SDK nor the `.env` reader
- `test_exit_code_tells_a_failed_verdict_from_a_failed_run` — 0 all pass, 1 a `fail`, one profile on request
- `test_failed_evaluation_keeps_the_previous_reports` — bad input, second profile or rename failing *(edge)*
- `test_a_folder_left_behind_does_not_fail_a_published_run` — cleanup fails after publication: warning, exit 0 *(edge)*

### P18 — Timeline, cortical map, chapters and evidence references stay synchronized in both directions, and switching reader profile keeps the current moment

These tests and those of P19 are `node:test` cases in `tests/js/`.

- `test_active_window_follows_the_time` — window boundaries, and every committed evidence time shows its window
- `test_map_shows_dominant_band_and_size_of_its_z` — strongest band, intensity from the size of Z, sign
- `test_unscored_region_is_never_shown_as_zero` — flagged window or null Z, while a Z of 0 keeps its color *(edge)*
- `test_chapters_and_evidence_follow_the_time` — chapter boundaries, gaps, pill names of both profiles and events on the timeline *(edge)*
- `test_event_badge_appears_only_at_notable_moments` — silent at rest, shift from the boundary, artifacts first *(edge)*
- `test_selecting_a_reference_moves_timeline_and_map` — time, pause and outlined region, until the next seek or play
- `test_profile_switch_keeps_the_moment` — profile keeps everything, session all but the selection
- `test_playback_starts_before_the_task_and_yields_to_the_reader` — opening moment, speed, scrubbing, the end and reduced motion

### P19 — The three demo sessions replay with both profiles and their grounding reports from static files alone, with no backend and no model call, and the page never claims more than those files say

- `test_every_demo_session_replays_from_committed_files` — every window of six stories, reading only `data/samples/`
- `test_a_session_that_fails_names_its_file_and_spares_the_others` — missing, foreign, truncated or inconsistent file *(edge)*
- `test_sessions_without_events_or_of_low_quality_say_so` — no event, no assessable baseline, low quality *(edge)*
- `test_coach_labels_say_the_state_in_words_without_numbers` — a word per band and direction, `Near rest` just below the threshold *(edge)*
- `test_observable_signal_says_why_a_window_reads_as_it_does` — artifact, brief, longer and sustained windows; a quiet window with a region past the threshold or one score missing, a fading nobody can see, a return to baseline *(edge)*
- `test_badge_claims_no_more_than_the_report` — references summed, nothing to verify, failure, missing, mismatched, contradictory or malformed report *(edge)*
- `test_site_loads_nothing_from_other_hosts` — no address of another host in the site's files

### P20 — The raw EEG, filtered EEG and Z-score charts stay on one time axis whatever the channel, metric and zoom, and show baseline, thresholds, events and artifact windows as the files hold them

An unscored window is never drawn as zero or bridged by a line, no sample extreme disappears at any
zoom, and hovering reads the three charts at the same instant.

- `test_charts_share_one_time_range` — zoom, pan, reset and switches keep one range inside 0–120 s *(edge)*
- `test_traces_keep_every_extreme_at_any_zoom` — a single spike survives, voltage range unchanged by zoom *(edge)*
- `test_z_chart_shows_baseline_thresholds_and_events` — band, thresholds from the file, cited windows, a transition as a shift
- `test_flagged_window_is_never_a_score` — no step or joining line, a Z of 0 drawn, an unscorable series says why *(edge)*
- `test_hover_reads_the_three_charts_at_one_instant` — samples, window and score or reason at 0, 59.98, 60 and 120 s *(edge)*

### P21 — Moving between Story View and Pipeline Inspector keeps the session and the current time, with all data read from static files

A time or event chosen in one view is the one shown by the other, and an unreadable
`signal_preview.json` is named in the Inspector without taking the Story View down.

- `test_switching_view_keeps_session_and_time` — both ways, entering pauses, the range moves to hold the time
- `test_every_demo_session_feeds_the_inspector` — three sessions, two channels, two metrics, only `data/samples/`
- `test_unreadable_preview_spares_the_story` — missing, foreign, short or non-numeric preview *(edge)*

## Other checks

- `test_javascript_suite_passes` — `pytest` runs the JavaScript tests and fails without Node

## Not covered

- The Git guardrail reads command text and stops mistakes, not evasion: Git run by a script file or
  another program, or named through a variable, is not seen, a heredoc fed to a shell is skipped, and
  contradictory options such as `merge --ff-only --no-ff` are not resolved. Bash `$'...'` quotes
  and comments inside backticks can hide the commands that follow.
  After `timeout` or `xargs` only the first two words that may start a command are checked, the
  second without earlier branch switches.
  The worktree check trusts the branch creation record, so a later rebase onto another branch is
  not reported.
- The Stop hook checks only the checkout containing the session's directory, so a dirty and red
  checkout left behind is not seen. It runs with the virtualenv of the launch directory, even when
  the active worktree has its own.
- `enforce-sdd.py` covers `Edit` and `Write`, not files written by a shell command, and checks that
  spec files exist, not that anyone approved them.
- Hooks are exercised through their command-line interface and a fake virtualenv; the Claude Code
  runtime that calls them is not part of the suite.
- Byte identity holds per platform and installed versions; `scipy` is not pinned.
- A process killed between the two replacements can leave one new and one old artifact.
- The subject is checked on file names, so a file renamed by hand is believed.
- Tests use synthetic recordings; the committed samples are validated against the schemas, not
  recomputed. A channel stuck at a constant value other than zero is not recognized as flat.

- No demo session has an engagement drop, so that event is exercised by synthetic values only.
- A baseline of few overlapping windows (4 in `Subject01`) gives a weak standard deviation that can
  inflate Z; `low_quality` lowers confidence but does not correct it.
- Baseline windows are also eligible for events, which makes events during rest less likely than on
  independent data.
- The threshold of 2 and the minimum of 2 windows are conventions; `Subject05` stays below them by a
  narrow margin (two isolated windows at 2.08 and 2.01).
- A `pass` of the grounding gate says nothing about meaning, register, direction of a change or
  over-interpretation beyond the clinical stems: a supported number attached to the wrong metric or
  event of its chapter passes.
- The gate reads English prose in the notations of its tests. It does not read `one`, ordinals,
  words such as `quarter` or `couple`, or units it does not list (`2 days` is read as the value 2),
  and it refuses some harmless wording (`second half`).
- A minus sign is read as `−` or as a dash against the number, or as the word `minus` or
  `negative`; after a spaced dash or an em dash the number is read as positive.
- The gate uses the chapter plan and the story rules of the writer, so a fault there goes unseen.
- Tests prove what is sent to the model and the structure of its reply, not that the prose is honest
  or in register; the clinical word list catches words, not implications.
- No test calls Azure AI Foundry, so a deployment that refuses the strict schema is seen only when a
  story is generated.
- A restore that fails, or a process killed while stories are replaced, can leave a mix of old and
  new files; the previous ones are then in a `previous-stories-*` folder, to be put back by hand.
- The page wiring in `app/js/ui/`, the markup and the styles are checked by hand in a browser, so a
  DOM or layout regression passes the suite; that model prose is inserted as text is part of it.
- The coach words and the sentences about the current window are written in the interface and no
  grounding report covers them: tests pin their rule, not that a reader draws no more from them.
- The badge trusts the report of its session and profile and does not recompute the file hashes in
  the browser; P17 keeps the committed reports in step with the committed stories.
- The search for other hosts reads the text of the site's files, so an address assembled at run
  time is not seen; the content security policy of the page is the second barrier.

- Pointer and key handling and the SVG painting of the Inspector (`app/js/ui/charts.js`,
  `pipeline.js`) are checked by hand in a browser, as are its layout and styles.

## Mutation check

2026-12-05 · M6 logic, uncommitted on top of `6b200e2` · `app/js/logic/trace.js`, `pipeline.js` and
the new lines of `state.js` and `session.js` · 33 mutations, 32 caught after adding a case for 1 first
survivor (a flag held only by `metrics.json`). The survivor drops the null filter of the Z axis, which
changes nothing because the axis always holds 0.

2026-12-03 · M1 code with the fixes from the PR review, uncommitted on top of `d8947fa` ·
`artifacts.py`, `metrics.py`, `session.py`, `ingest.py`, `export.py`, `schemas.py` · 22 mutations,
22 caught. A first run of 15 had left both band edges in `metrics.py` uncovered, which led to
`test_band_edge_frequency_belongs_to_the_upper_band`.

2026-12-03 · M2 code, uncommitted on top of `7508c19` · `event_detector/baseline.py`, `detect.py`,
`report.py` · 20 mutations, 20 caught. A first run had left the rename in `report.py` uncovered,
which led to `test_failed_publication_keeps_the_previous_events`. The review before the PR found 4
more survivors in `detect.py` (windows of a return transition, `abs` on negative values), now caught
on top of `bd8b427`.

2026-12-03 · M3 code, uncommitted on top of `3014e52` · `storyteller/plan.py`, `prompts.py`,
`rules.py`, `story.py`, `azure_model.py` · 26 mutations, 25 caught after adding tests for 5 first
survivors (nested and late episodes, `part_of` metric and direction, chapter of a crossing). The
survivor removes the chapter id comparison in `build_story`, which `check_story` repeats: only the
error message changes. The reading of `.env`, the `/openai/v1` suffix, the SDK headers and prompt
version 3 and the publication through copies on disk are later than this run.

2026-12-04 · M4 code at `3181910` · `evals/grounding.py`, `evals/__main__.py`, report contracts in
`schemas.py` · 31 mutations, 31 caught. A run before the PR review had left 6 survivors (facts of a
chapter, unplanned chapter, refused expression opening a range), now covered.

2026-12-04 · M5 redesigned logic, uncommitted at the time, committed in `8452118` · `app/js/logic/words.js`,
`signal.js`, `inspector.js`, `view.js`, `session.js` · 26 mutations, 26 caught after adding cases
for 5 first survivors (a Z of exactly 2, a metric already in an event, opposite signs and the start
of a run, the note on σ). `state.js` is unchanged since an earlier run of the same day that caught
all its mutations.

2026-12-04 · M5 copy rules, uncommitted at the time, committed in `8452118` · `app/js/logic/signal.js`,
`inspector.js`, `session.js` · 17 mutations, 17 caught after adding a case for 1 first survivor (a
window of a transition before the boundary). Earlier mutations of unchanged lines still apply.

2026-12-04 · M5 review fixes, on top of `7896ae2` and uncommitted at the time ·
`app/js/logic/signal.js` and the copy rules above · 19 mutations, 19 caught after adding cases for
2 first survivors (a transition window past the threshold on the opposite side, or below it).

2026-12-04 · M5 pull request review, on top of `f6795a4` and uncommitted at the time ·
`app/js/logic/session.js`, `signal.js` · 11 mutations on the new lines, 11 caught after adding a
case for 1 first survivor (a swing back exactly to the threshold); the 17 earlier ones that still
apply are caught too.

