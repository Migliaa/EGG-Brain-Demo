# Validation: M1 — Ingestion and signal core

All tests run offline on synthetic `.edf` files generated at test time. `ruff check .`,
`ruff format --check .`, `mypy` and `pytest -x -q` pass locally and in CI on Ubuntu and Windows.

| Requirement | Check (test name, command or artifact) | Expected result |
|---|---|---|
| R1 | `test_loader_normalizes_channel_names_into_canonical_order` | `EEG Fp1`-style names, any case and file order, give the 19 canonical channels; `A2-A1` and `ECG` are dropped |
| | `test_session_joins_last_minute_of_rest_with_first_minute_of_task` | marked samples show the 120 s come from those two segments |
| | `test_loader_rejects_unusable_recordings` | a missing channel, two names mapping to one channel, a rate other than 500 Hz and a segment under 60 s each raise an error naming the cause |
| | `test_loader_rejects_a_required_channel_recorded_at_another_rate` | one of the 19 channels at 250 Hz is refused; a slower extra channel is not |
| | `test_session_rejects_files_not_named_after_its_subject` | another subject's file or swapped rest and task files are refused |
| | `test_filter_keeps_alpha_and_removes_drift_and_line_noise` | a 10 Hz sinusoid keeps its amplitude within 5%; 0.2 Hz and 50 Hz ones lose at least 90% |
| | `test_artifact_window_is_flagged_with_its_channels` | an excursion above 150 µV flags exactly the windows containing it and names its channel; one below flags none |
| R2 | `test_metrics_cover_the_session_in_23_windows` | starts 0 to 110 s in steps of 5; conditions are `rest` up to 50 s, `transition` at 55 s, `task` from 60 s |
| | `test_band_power_matches_known_sinusoids` | each sinusoid's power, half its squared amplitude, lands in its band within 5% |
| | `test_regional_ratios_ignore_central_channels` | regions, workload and engagement match hand-computed values; changing `C3`, `C4` or `Cz` moves none of them; `F7` and `F8` move `frontal` |
| | `test_preview_holds_fz_and_pz_at_50_hz` | four traces of 6000 samples; a 10 Hz component survives in raw and filtered, a drift only in raw |
| | `test_invalid_values_write_no_artifacts` | a non-finite metric, such as from a flat channel, fails validation and neither file is written |
| | `test_failed_publication_keeps_the_previous_artifacts` | when one file cannot be replaced, the output folder is left as it was |
| | `test_committed_samples_match_the_schemas` | `data/samples/Subject08/`, `Subject05/` and `Subject01/` each hold both files, which validate and name only their folder's subject and source files |
| R3 | `test_separate_runs_write_identical_bytes` | two command-line runs in separate processes, with different hash seeds and input folders, give identical files |
| | `python -m signal_core …` on the real files of the three subjects, then `git status --short data/samples` | a second run leaves the committed files unchanged; each session has 23 windows, with 0 flagged for `Subject08`, 0 for `Subject05` and 14 for `Subject01` |
