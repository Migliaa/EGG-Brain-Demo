# Requirements: M3 — Grounded storyteller

R1–R3 are copied into `TESTS.md` as properties P13–P15, with the wording in bold.

- **R1** — **A story is built from `events.json` alone and cites exactly the events of that file,
  or it is not published.** Chapters and `evidence_refs` (`event_id`, `timestamp_s`,
  `metric_value`) are taken from the events by code; the model returns only schema-constrained
  titles and narratives. A story that fails the schema, cites other evidence, names an unknown
  event or uses clinical terms is refused, and any failed run exits with a message and keeps the
  previous files. The model is a deployment on Azure AI Foundry behind an injected interface, so
  tests need no network; its connection settings come from the ignored `.env` file, or from
  environment variables without it, and appear in no message or artifact, apart from the
  model name returned by the service, which may begin with the deployment name.
- **R2** — **Both reader profiles tell the same chapters and evidence in their own register, and a
  session without events or of low quality is told as such.** `researcher` and `coach` receive the
  same facts with different writing rules, which forbid diagnosis and require probabilistic
  wording. Overlapping events share one chapter. A session without events gets chapters without
  evidence, and a session that is not `ok` carries a reliability notice written by code.
- **R3** — **The six committed demo stories are valid against the schema and against the committed
  `events.json` they were generated from.** `Subject08`, `Subject05` and `Subject01` each have a
  `researcher` and a `coach` story.

## Out of scope

- Checking numbers inside the prose, the LLM judge, `eval_report.json` and Langfuse (M4).
- Charts, map, profile selector (M5–M6); live generation from the site.
- Changes to M1 and M2 code, contracts or committed artifacts.
- Keyless Entra ID authentication; creating or managing the Azure deployment.
- Other languages, profiles or providers; streaming; batch generation; automatic regeneration of a
  refused draft; byte-for-byte reproduction of generated prose.
