# Plan: M3 — Grounded storyteller

## Approach

Deterministic core, probabilistic shell. From one `events.json`, code decides the chapters, copies
the evidence references and writes the notices; the model receives a brief of that plan and returns
only a title and a narrative per chapter, as a structured output. Code assembles the story,
validates it against the events, and publishes it or nothing.

## Facts on the committed sessions

| Subject | Status | Events | Chapters under the rules below |
|---|---|---|---|
| 08 | `ok` | workload transition 45–75 s, workload peak 60–120 s | 0–45 (none), 45–120 (both events) |
| 05 | `ok` | none; isolated windows reach workload Z 2.08 and 2.01 | 0–60 (none), 60–120 (none) |
| 01 | `low_quality` | workload peaks 70–85 s and 90–105 s | 0–60 (none), 70–85, 90–105 |

`Subject08` engagement reaches Z 2.1 without producing an event, because only drops are detected,
so the absence of an event is not evidence that a metric stayed flat.

## Decisions

| Topic | Choice |
|---|---|
| Input | `events.json` only; the command has no option for another data file |
| Episodes | events whose intervals overlap (start before the running end) form one chapter; touching intervals do not |
| Chapters | an opening chapter from 0 to the earlier of 60 s and the first episode, then one per episode; with no events, one for rest (0–60) and one for task (60–120); ordered, without overlap, not necessarily covering the session |
| Same phenomenon | a transition sharing a window with a peak or drop of the same metric and threshold sign is marked `part_of` it in the brief and told once |
| `timestamp_s` | peak or drop: start of the first evidence window whose Z equals `peak_value`; transition: the boundary, the start of its first window after |
| `metric_value` | the event's `peak_value`, with `value_kind` `extreme_z` (peak, drop) or `mean_z_shift` (transition), so the two are never read as the same quantity |
| Brief sent to the model | quality counts, detection rule, planned chapters and their events, and per chapter two flags: holds flagged windows, holds threshold crossings that formed no event. No Z series, baseline statistics or regional scores |
| Notices | written by code: `spliced_session` and `non_clinical` always, `data_quality` when status is not `ok`, with the clean window counts |
| Profiles | one shared system prompt plus one register block each; the brief is identical |
| Researcher register | metric names, Z-scores, values with their kind, regions, confidence, limits |
| Coach register | plain language, no statistical jargon; direction, timing and strength; no health advice |
| Language rules | English; probabilistic wording; only numbers present verbatim in the brief; `primary_region` described as where the larger change of the metric was seen; nothing claimed outside the chapter |
| Draft checks | refused: chapter ids differing from the plan, empty or over-long text (title 80, narrative 900 characters), an `evt-` id not among the chapter's references, a clinical term (stems `diagnos`, `disorder`, `disease`, `patient`, `symptom`, `clinic`, `treatment`, `therap`, `medical`, `adhd`, `dyscalculia`, `anxiety`, `depress`, `impair`) |
| Provenance | `events_sha256`, `served_model` as returned by the service, `prompt_version` |
| Failure | invalid input, missing setting, API error, content filter, refusal, truncated or invalid reply: exit 1 with a message; no retry beyond the SDK's own on transport errors |
| Publication | all requested profiles are generated and validated first, then staged and renamed; previous files are copied aside before the first rename and restored by renaming, and a copy that cannot be restored stays on disk, its folder named in the error |
| Files | `story.researcher.json` and `story.coach.json` in the session folder; `session_id` is the subject id |
| Client | `StoryModel` protocol; one adapter module is the only importer of the SDK; tests inject a stub |
| Provider | a model deployed on Azure AI Foundry, called through `openai==3.63.0` |
| API surface | the v1 API: `OpenAI` client on `<endpoint>/openai/v1/` without `api-version`; Chat Completions with a strict `json_schema` response format; no sampling parameter, which some deployments reject |
| Model | whatever the deployment serves, provided it supports strict structured outputs; the code names no model |
| Strict schema | `StoryDraft` has only required fields, no additional properties and no length keyword, which strict mode does not accept; lengths are checked by code |
| Connection settings | `AZURE_OPENAI_ENDPOINT` (an `https` resource URL), `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_DEPLOYMENT`, read only by the adapter; when the repository holds a `.env` file the three come from it alone, so variables of the machine meant for other projects are never used, otherwise from the environment; a missing or non-`https` setting is reported by name. The SDK's organization and project taken from the machine are dropped, and a run with `OPENAI_CUSTOM_HEADERS` set is refused |
| Secrecy | no message or artifact holds the endpoint, key or deployment name, except that `served_model` is recorded as returned even when it begins with the deployment name; API errors are reported as error class, HTTP status and error code, without the service's message or body |
| Tracing | none in M3; Langfuse, tracing included, enters in M4 |

## Alternatives rejected

- Model chooses chapters and cites evidence, code validates: it makes the model copy timestamps and
  values, turns correct-by-construction references into rejections and lets the two profiles of one
  session disagree on their evidence.
- Sending the whole `events.json`: the window series invites derived numbers and narration of
  crossings that the detector did not accept.
- `AzureOpenAI` client with a dated `api-version`: the v1 API needs neither, and the version would
  have to be maintained.
- Responses API: Chat Completions is the surface Foundry documents for models of other providers.
- Keyless Entra ID authentication: it adds the Azure identity library and a sign-in step to a
  command run by hand a few times.
- Templated stories without a model: reproducible, but no adaptation of register, which is what the
  milestone shows.
- One `story.json` holding both profiles: the contract has one `profile` per story.
- Low-quality warning left to the prompt: nothing offline could guarantee it.
- Checking narrative numbers in M3: it is level 1 of M4.

## Modules and interfaces

```
src/schemas.py                      Story, Chapter, EvidenceRef, Notice, Generation, StoryDraft, ChapterDraft
src/storyteller/plan.py             plan_chapters(events), notices(events)
src/storyteller/prompts.py          PROMPT_VERSION, build_request(events, profile) -> StoryRequest
src/storyteller/model.py            StoryModel.draft(request) -> ModelReply(draft, served_model)
src/storyteller/rules.py            text limits, clinical terms, check_text(...)
src/storyteller/azure_model.py      AzureStoryModel.from_environment(environ)
src/storyteller/story.py            build_story(events, events_sha256, profile, model) -> Story
                                    check_story(story, events, events_sha256); write_stories(...)
src/storyteller/__main__.py         python -m storyteller --events <events.json> --out <dir>
                                    [--profile researcher|coach]   (default: both)
```

`story.<profile>.json`:

```
schema_version   1
session_id       subject id
profile          researcher | coach
quality_status   ok | low_quality | insufficient_baseline
generation       provider "azure-ai-foundry", served_model, prompt_version, events_sha256
notices[]        kind: spliced_session | non_clinical | data_quality, text
chapters[]       chapter_id "ch-01", title, start_s, end_s, narrative,
                 evidence_refs[]: event_id, timestamp_s, metric_value,
                                  value_kind: extreme_z | mean_z_shift
```

`StoryDraft`, the structured output: `chapters[]` of `chapter_id`, `title`, `narrative`.

The schema refuses chapters out of order, overlapping or outside 0–120 s, an event referenced
twice, and notices that do not match `quality_status`. `check_story` rebuilds chapters, references
and notices from the events and requires equality.

## Steps

1. Add P13–P15 from `requirements.md` to `TESTS.md`, with the limits under "Not covered".
2. Write a stub model and synthetic `Events` builders, then each test of `validation.md` before the
   code it checks.
3. Add the contracts to `src/schemas.py`; implement plan, prompts, story, command line.
4. Implement the adapter against the installed SDK, tested with a fake SDK client; add
   `storyteller` and `openai` to `pyproject.toml`; update `specs/tech-stack.md` (provider and SDK,
   `story.json` contract and file names, Langfuse from M4).
5. Generate the six stories (needs the three settings and a deployment), read each against the
   checklist in `validation.md`,
   extend `data/samples/README.md` and the status line of `README.md`.

## Risks

- Generation is not reproducible: the committed stories can be checked against their events, not
  regenerated byte for byte.
- Until M4, numbers written inside the prose are constrained by the prompt and a human read only.
- Offline tests prove structure and what is sent to the model, not that its prose is honest or in
  register.
- The clinical term list catches words, not implications, and refuses negated uses too.
- Chapters leave stretches uncovered (`Subject01` 60–70, 85–90, 105–120 s); M5 must handle a time
  with no chapter.
- Foundry documents strict structured outputs for OpenAI models; a deployment of another provider
  may refuse the response format, and the run then fails.
- Prose quality and cost depend on the chosen deployment; neither is measured.
- `served_model` comes from the service: if it echoed the deployment name, that name would be
  committed, so it is checked in the human read.

## Open questions

None. Decided with the human on 2026-12-03: references and chapter boundaries written by code, a
model deployed on Azure AI Foundry called through the OpenAI SDK, connection settings from the
ignored `.env` file ahead of the machine's variables (changed during implementation), and all
Langfuse work, tracing included, in M4. After the generation the human kept the model name
returned by the service, which begins with the name of their deployment.
