# Validation: M3 — Grounded storyteller

All tests run offline, without credentials, on synthetic or committed `Events` and a stub model.
`ruff check .`, `ruff format --check .`, `mypy` and `pytest -x -q` pass locally and in CI on Ubuntu
and Windows.

| Requirement | Check (test name, command or artifact) | Expected result |
|---|---|---|
| R1 | `test_story_is_built_from_events_json_alone` | a folder holding only `events.json` yields both stories |
| | `test_evidence_refs_are_copied_from_events` | hand-computed `timestamp_s`, `metric_value` and `value_kind` for a peak, a drop and a transition |
| | `test_model_request_holds_no_window_series` | the request carries no Z series, baseline statistics or regional scores |
| | `test_draft_departing_from_the_plan_is_refused` | missing, extra or repeated chapter, empty or over-long text, foreign `evt-` id and each clinical stem are refused |
| | `test_story_departing_from_its_events_is_refused` | a stored story with an unknown event, altered timestamp or value, dropped reference, missing notice or other hash fails the check |
| | `test_failed_generation_keeps_the_previous_stories` | invalid or missing input, model error, refused draft on the second profile or failed rename exit 1 with a message and change no file |
| | `test_failed_restore_keeps_the_previous_stories_on_disk` | when the restore fails too, the previous files stay on disk and the message names where |
| | `test_unusable_model_reply_is_an_error` | through a fake SDK client: refusal, content filter, truncation, invalid JSON and API error raise; the served model is recorded |
| | `test_model_is_asked_for_a_strict_schema` | the request names the deployment and a strict schema with every field required, no additional properties and no length keyword |
| | `test_connection_settings_come_from_the_environment` | each missing setting and a non-`https` endpoint are refused by variable name; the client targets `<endpoint>/openai/v1/`, also when the endpoint already ends with that path |
| | `test_env_file_replaces_inherited_connection_settings`, `test_environment_is_used_without_an_env_file` | with a `.env` the three settings come from it alone; without it, from the environment |
| | `test_client_ignores_the_organization_and_project_of_the_machine`, `test_headers_injected_by_the_machine_stop_the_run` | no header of another project reaches the service |
| | `test_connection_settings_never_reach_messages_or_stories` | marker values of the three variables are absent from output, errors of a failing service and the written stories |
| R2 | `test_profiles_share_chapters_and_evidence` | the two stories differ only in profile and prose |
| | `test_each_profile_sends_its_own_register` | same brief, own register block, shared rules against diagnosis and for probabilistic wording |
| | `test_overlapping_events_are_told_as_one_chapter` | a transition and its peak share a chapter and are marked as one phenomenon; touching or separate events do not merge |
| | `test_a_sustained_rise_the_rule_ignores_is_not_called_brief` | a long crossing in an undetected direction is flagged, and the rules forbid calling it brief |
| | `test_session_without_events_gets_chapters_without_evidence` | a rest and a task chapter, no references, crossings that formed no event flagged in the brief |
| | `test_session_that_is_not_ok_carries_a_reliability_notice` | `low_quality` and `insufficient_baseline` notices state the clean window counts; `ok` has none |
| R3 | `test_committed_stories_match_their_events` | the six files pass schema and `check_story` against the committed `events.json`, with the current `prompt_version` |
| | `test_demo_stories_show_their_declared_behaviour` | `Subject08` cites both events in one chapter, `Subject05` cites none, `Subject01` carries the reliability notice |
| | human read of the six stories, recorded in the PR | `Subject08` tells one shift; `Subject05` reports no sustained change without inventing peaks or claiming a flat signal; `Subject01` states its limits and claims no continuity between peaks; every number is in `events.json`; registers differ; no diagnosis; no endpoint, key or deployment name in the files, apart from a `served_model` that begins with it |
| | `git diff --stat origin/main -- 'data/samples/*/events.json' 'data/samples/*/metrics.json' src/signal_core src/event_detector` | empty |
