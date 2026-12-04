# AGENTS.md

Cognitive Load Storyteller turns an EEG session into a chaptered visual story about cognitive state.
A deterministic Python core (`src/`) computes every number; a language model only narrates the
detected events; a static site (`app/`) shows precomputed JSON. Raw EEG samples never reach a model
or an external service, and the product makes no clinical claim. Product boundaries are in
`specs/mission.md`, dependencies and data contracts in `specs/tech-stack.md`.

Constraints are enforced by tooling where a check exists; rules without one still apply. When a
check fails, fix the cause; never route around it.

## Commands

Run inside the activated `.venv` (`python -m venv .venv`, then `pip install -e . pytest ruff mypy`).
`pytest` also runs the JavaScript tests, which need Node 20+ on the `PATH`.

- Lint: `ruff check .` and `ruff format --check .`
- Types: `mypy`
- Tests: `pytest -x -q`
- All three must pass before a task is done.

## Layout

- `src/` application code, created milestone by milestone
  - `schemas.py` Pydantic data contracts
  - `signal_core/` ingestion, filtering, band power (M1)
  - `event_detector/` baseline, Z-scores, events (M2)
  - `storyteller/` story generation from `events.json` (M3)
  - `evals/` deterministic grounding checks (M4)
- `stubs/` type declarations for the library calls used from packages without types
- `app/` static site (M5–M6), no build step: `js/logic/` holds every decision about what is shown,
  `js/ui/` only paints it and dispatches actions
- `data/samples/` precomputed JSON read by the site, one folder per session
- `data/raw/` downloaded recordings, ignored by Git
- `tests/` pytest suite, including the tests of the hooks; `tests/js/` holds `node:test` cases
  named `test_*`
- `TESTS.md` map from properties to tests, kept in step by `scripts/check_tests_map.py`, which the
  test suite runs
- `specs/` constitution (`mission.md`, `tech-stack.md`, `roadmap.md`), `specs/features/<name>/` and
  the three file templates in `specs/templates/`
- `docs/adr/` architecture decision records
- `.claude/` hooks, skills, review agents

## Forbidden workarounds

- No `# noqa`, `# type: ignore`, `# pyright: ignore`, `# fmt: off`.
- No `sleep()` / `time.sleep()` / `asyncio.sleep()` to hide races or wait for state; wait on a
  condition or fix the ordering.
- No bare `except:` or `except Exception:` that swallows errors.
- No comments tagged `hack`, `workaround`, `temporary`.
- No weakening of lint, type, or test config to make a failure disappear.
- No deleting or skipping a failing test to get green.

## Comments

Target near-zero comments (hook limit: 5% of lines). Express intent with names, types, and small
functions. A comment is allowed only for a non-obvious *why* that code cannot carry.

## Gardening Rule

When the same mistake is made or corrected twice, do not add prose here. Encode it as a ruff
rule, a mypy setting, a test, or a hook in `.claude/hooks/`, then commit it with the fix.

## Spec-Driven Development

1. Work on a feature branch, never on `main` or `master`.
2. Interview the user about tradeoffs, then write `specs/features/<name>/{plan,requirements,validation}.md`
   (start from `specs/templates/`).
3. Commit the spec alone and stop for human approval.
4. Run `/clear` so implementation starts from the spec, not from the conversation.
5. Implement against `validation.md`; every acceptance criterion maps to a test or an artifact.
6. Run `sdd-changelog` before merge.

`.claude/hooks/enforce-sdd.py` blocks `src/` edits on `main`/`master` or without constitution and
spec files, via `Edit`/`Write` only (not shell writes). It checks that files exist, not commit or
approval; one complete feature spec unlocks all later features.

## Properties and requirements

- Each one states observable product behavior or a real architectural choice. Aim for 1–3 per PR.
- Add none for what is obvious or already guaranteed repository-wide (this file, the data
  boundaries in `specs/mission.md`, existing properties in `TESTS.md`), unless the PR introduces a
  new system boundary.
- The human author must be able to explain and defend each one aloud in review, without relying
  on implementation trivia.

## Pull request scope

- An atomic PR is one complete, coherent unit of value, not a fragment of it.
- Never split a feature or milestone into several PRs (such as `M3a`, `M3b`) before proposing the
  split to the human and getting explicit approval.

## Review

Before opening a PR, run the `security-reviewer` and `pattern-reviewer` agents. Fill every
section of `.github/pull_request_template.md`.

## Git

- Conventional Commits (`feat:`, `fix:`, `chore:`, `docs:`, `test:`, `refactor:`).
- One logical change per commit. PRs reference an issue with `Closes #<n>`.
- Never commit secrets, `.env`, or tokens. Read credentials from environment variables.
- New branches and worktrees start from `main` or `origin/main`. `.claude/hooks/guard-git.py` blocks
  other bases, commits and pushes to `main`, `git reset --hard` and forced `git clean`;
  `check-worktree-base.py` warns at session start. Ask the user to run a blocked command.
