# Validation: M4 — Deterministic grounding evals

All tests run offline, without credentials, on synthetic or committed artifacts.
`ruff check .`, `ruff format --check .`, `mypy` and `pytest -x -q` pass locally and in CI on Ubuntu
and Windows.

| Requirement | Check (test name, command or artifact) | Expected result |
|---|---|---|
| R1 | `test_anchored_story_passes_the_gate` | a synthetic story quoting its facts passes, with hand-counted `checked` |
| | `test_supported_notations_pass_the_gate` | `2` for `2.0`, typographic minus, ranges with `to`, `and` and a dash, `60-second` |
| | `test_unsupported_value_fails_the_gate` | an invented, rounded or sign-flipped value, in a title or narrative, is a `value` violation |
| | `test_unsupported_timestamp_fails_the_gate` | a time of another chapter or of none, at either end of a range, and a value written as a time |
| | `test_foreign_event_id_fails_the_gate` | an unknown id and an id of another chapter, in any letter case |
| | `test_unsupported_expression_fails_the_gate` | percentage, other unit, spelled-out number, magnitude word, channel name |
| | `test_broken_story_rule_fails_the_gate` | another source hash, altered evidence, notice or chapter interval, or a clinical term is a `story_contract` violation with the reason |
| | `test_altered_chapter_cannot_widen_its_own_facts` | a stretched or unplanned chapter does not make a foreign number supported |
| R2 | `test_report_schema_refuses_contradictory_reports` | verdict against violations; chapter and field against the kind |
| | `test_committed_reports_are_reproduced_from_committed_artifacts` | two processes with other hash seeds rewrite the six files byte for byte; all six are `pass` |
| | `test_evals_load_no_model_or_settings_library` | importing the command loads neither `openai` nor `dotenv` |
| | `test_exit_code_tells_a_failed_verdict_from_a_failed_run` | 0 all `pass`; 1 reports written with a `fail`; one profile can be requested |
| | `test_failed_evaluation_keeps_the_previous_reports` | missing or invalid input, mismatched profile, second profile unreadable or failed rename exit 2 and change no file |
| | `python -m evals --session data/samples/<subject>` for the three subjects | exit 0, no diff on the committed reports |
| | `git diff --stat origin/main -- 'data/samples/*/events.json' 'data/samples/*/metrics.json' 'data/samples/*/story.*.json' src/signal_core src/event_detector` | empty |
