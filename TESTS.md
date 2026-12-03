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

## Mutation check

2026-12-03 · M1 code with the fixes from the PR review, uncommitted on top of `d8947fa` ·
`artifacts.py`, `metrics.py`, `session.py`, `ingest.py`, `export.py`, `schemas.py` · 22 mutations,
22 caught. A first run of 15 had left both band edges in `metrics.py` uncovered, which led to
`test_band_edge_frequency_belongs_to_the_upper_band`.

2026-12-03 · M2 code, uncommitted on top of `7508c19` · `event_detector/baseline.py`, `detect.py`,
`report.py` · 20 mutations, 20 caught. A first run had left the rename in `report.py` uncovered,
which led to `test_failed_publication_keeps_the_previous_events`. The review before the PR found 4
more survivors in `detect.py` (windows of a return transition, `abs` on negative values), now caught
on top of `bd8b427`.
