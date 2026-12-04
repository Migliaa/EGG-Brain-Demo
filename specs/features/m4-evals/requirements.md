# Requirements: M4 — Deterministic grounding evals

R1–R2 are copied into `TESTS.md` as properties P16–P17, with the wording in bold.

- **R1** — **The grounding gate passes a story anchored to its `events.json` and fails any story
  that introduces a number, timestamp or `event_id` that file does not support, or breaks a story
  rule.** Support is judged chapter by chapter, times apart from other values, without rounding;
  percentages and other derived expressions are refused. The story rules are those of M3, clinical
  terms included.
- **R2** — **Each of the six demo stories has a schema-validated `eval_report.<profile>.json` that
  anyone can reproduce byte for byte, offline, from the committed events and story.** The report
  states the verdict, how many numbers, times and references were checked, and every violation. A
  run that cannot complete writes nothing and keeps the previous reports.

## Out of scope

- LLM judge, semantic faithfulness, register fit, tracing and Langfuse, golden set of defective
  stories; any network or model call.
- The Trust & Evals badge and drawer and any change to `app/` (M5–M6).
- Changes to M1–M3 behavior, to the story prompt or to committed events and stories.
- Repairing or regenerating a story that fails.
