# Cognitive Load Storyteller

A portfolio demo that turns an EEG session into a chaptered visual story about mental workload and
attention, from rest to mental arithmetic. Every number comes from deterministic Python; a language
model only narrates the detected events, and deterministic evals check its numbers and references
against them.

Status: M1–M4 build the three demo sessions in [`data/samples/`](data/samples/README.md), from the
signal to a `researcher` and a `coach` story of each, with a grounding report per story. Milestones
are in [`specs/roadmap.md`](specs/roadmap.md).

## Pipeline

```mermaid
flowchart LR
    EDF[PhysioNet EDF] --> M1[M1 signal core]
    M1 --> MJ[metrics.json<br/>signal_preview.json]
    MJ --> M2[M2 event detector]
    M2 --> EJ[events.json]
    EJ --> M3[M3 storyteller]
    M3 --> SJ["story.researcher.json<br/>story.coach.json"]
    SJ --> M4[M4 evals]
    M4 --> RJ["eval_report.researcher.json<br/>eval_report.coach.json"]
    MJ & EJ & SJ & RJ --> UI[M5–M6 static site]
```

## Scope

Scalp EEG measures macro-rhythms: the demo does not read thoughts and makes no diagnosis. Boundaries
and simplifications are in [`specs/mission.md`](specs/mission.md).

## Development

```
python -m venv .venv
.venv/Scripts/activate        # Windows; on Linux and macOS: source .venv/bin/activate
pip install -e . pytest ruff mypy
ruff check . && ruff format --check . && mypy && pytest -x -q
```

The workflow (spec first, then implementation) and the rules enforced by hooks and CI come from
[aep-starter](https://github.com/Migliaa/aep-starter); see [`AGENTS.md`](AGENTS.md) and
[`TESTS.md`](TESTS.md).

## License

MIT
