# Plan: M4 — Deterministic grounding evals

## Approach

Pure Python, offline. From one `events.json` and one story, code extracts every number, time and
`event_id` from the prose, accepts only what the chapter's own facts support, applies the M3 story
rules again and writes `eval_report.<profile>.json` with the verdict, the counts and the violations.

## Facts on the committed stories

A probe of the number rules below over the six stories found 37 numbers in titles and narratives,
all supported by their chapter, and no percentage, spelled-out number or magnitude word.

## Decisions

| Topic | Choice |
|---|---|
| Scope | deterministic grounding only: no LLM judge, no tracing service, no network, no settings; chosen to keep a portfolio demo small and quick to deliver |
| What a `pass` means | numbers, times, event references and story rules agree with the events; it says nothing about meaning, register, direction of a change or over-interpretation, and M6 must not label it faithfulness |
| Input | `events.json` and `story.<profile>.json` of one session folder |
| Allowed times of a chapter | 0, `boundary_s`, `duration_s`, `window_s`, `step_s`, and, from the chapter planned from the events, its start, end and the `start_s`, `end_s`, `timestamp_s` of its events |
| Allowed values of a chapter | `z_threshold`, `min_consecutive_windows`, `transition_windows`, the five quality counts, and `metric_value` and `threshold_used` of its events |
| Unplanned chapter | a story chapter whose id the plan does not hold gets the session facts only |
| Time or value | a number followed by `s`, `sec`, `second` or `seconds` (also `60-second`), and both ends of `A to B s`, `A and B s`, `A–B s`, is a time; every other number is a value |
| Matching | decimal equality (`2` equals `2.0`), sign included, typographic minus normalized, no rounding or tolerance |
| Refused expressions | percentages; numbers followed by minutes, ms, Hz, µV or `times`; spelled-out cardinals from two up; `twice`, `double`, `triple`, `half`, `-fold`; digits glued to letters, such as a channel name |
| Event ids | every `evt-` id in a title or narrative belongs to the evidence of that planned chapter |
| Story rules | `storyteller.story.check_story`: source hash, session, quality, notices, chapters, evidence references, text limits and clinical terms; it stops at its first problem, reported as one violation |
| Verdict | `pass` only with no violation |
| Reproducibility | the report holds no time, path or machine detail; the same inputs give the same bytes |
| Unreadable input | a missing file, a failed schema or a profile differing from the file name is a failed run, not a `fail` verdict |
| Exit code | 0 every verdict `pass`; 1 reports written with a `fail`; 2 nothing written |
| Publication | all requested reports are built first, then published with the M3 staging and restore, made a public function of `storyteller.story` |
| Dependencies | none added |

## Alternatives rejected

- Binary LLM judge with Langfuse tracing: it would cover meaning and register, at the price of two
  services, their credentials, a golden set to show the judge can fail a story, and verdicts that
  cannot be reproduced.
- Allowing any number found anywhere in `events.json`: its 23 windows of Z-scores and baseline
  statistics would support values the story was never given.
- Untyped numbers per chapter: a threshold or a count would pass as a time.
- Numeric tolerance or rounding: M3 requires numbers verbatim, and a tolerance has to be defended.
- Listing every supported mention in the report: the drawer needs counts and violations, and
  `evidence_refs` already drive the highlighting.
- One report per session: M3 writes one story per profile.

## Modules and interfaces

```
src/schemas.py             EvalReport, EvalInputs, CheckedCounts, Violation
src/evals/grounding.py     evaluate(story, events, story_sha256, events_sha256) -> EvalReport
src/evals/__main__.py      python -m evals --session <folder> [--profile researcher|coach]
                           (default: both)
```

`eval_report.<profile>.json`, in the session folder:

```
schema_version   1
session_id       from the events
profile          researcher | coach
quality_status   from the events
verdict          pass | fail
inputs           events_sha256, story_sha256
checked          values, timestamps, event_ids (read in the prose), evidence_refs
violations[]     kind: story_contract | event_id | timestamp | value | unsupported_expression
                 chapter_id, field (title | narrative): null for story_contract
                 detail: the text found, or the reason of the broken rule
```

The schema refuses a verdict that contradicts the violations, and a violation whose chapter and
field do not fit its kind.

## Steps

1. Add P16–P17 from `requirements.md` to `TESTS.md`, with the limits under "Not covered".
2. Contracts, then each test of `validation.md` before the code it checks.
3. Gate, command and publication; add `evals` to `pyproject.toml`.
4. Write the six reports; extend `data/samples/README.md` and the status line of `README.md`.

## Risks

- A supported number attached to the wrong metric or event of its chapter passes, and so does a
  story that tells a rise as a fall without a wrong number.
- Over-interpretation is caught only through the clinical stems of M3.
- The rules refuse some harmless wording (`second half`) and do not read `one` or ordinals.
- Number extraction is tuned to English prose in the notations listed above.
- `evals` depends on the planning and rules of `storyteller`, so a fault there is shared by writer
  and checker.

## Open questions

None. Decided with the human on 2026-12-04: M4 is deterministic and offline; the LLM judge,
Langfuse and the golden set of defective stories are dropped.
