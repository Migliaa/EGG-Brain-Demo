# Cognitive Load Storyteller

A portfolio demo that turns an EEG session into a chaptered visual story about mental workload and
attention, from rest to mental arithmetic. Every number comes from deterministic Python; a language
model only narrates the detected events, and deterministic evals check its numbers and references
against them.

Status: M1–M4 build the three demo sessions in [`data/samples/`](data/samples/README.md), from the
signal to a `researcher` and a `coach` story of each, with a grounding report per story, M5 replays
them in the Story View and M6 shows their signal in the Pipeline Inspector. Milestones are in [`specs/roadmap.md`](specs/roadmap.md).

## Story View

A static page in [`app/`](app/index.html): a 2D cortical map of four regions synchronized with a
timeline and the story chapters, for the three sessions and both reader profiles. From the
repository root:

```
python -m http.server 8000 --bind 127.0.0.1
```

then open <http://localhost:8000/app/>. If the page stays on "Loading" and the console says a module
was refused for its type, Windows is serving `.js` files with the wrong type; use this instead:

```
python -c "import http.server as s; s.SimpleHTTPRequestHandler.extensions_map['.js'] = 'text/javascript'; s.test(s.SimpleHTTPRequestHandler, port=8000, bind='127.0.0.1')"
```

Publishing the root of `main` with GitHub Pages serves the same layout, and the root `index.html`
redirects to the page. The fonts in `app/fonts/` are distributed under the SIL Open Font License.

## Pipeline Inspector

The second view of the same page, switched from the header: raw and filtered `Fz` or `Pz` and the
workload or engagement Z-score of the session on one time axis, with the rest baseline band,
thresholds, events and artifact windows. Drag on a chart to zoom, drag the strip below to move,
click to set the moment shown by the Story View. The released recordings were already cleaned by
their authors, so the two traces differ mostly by slow drift.

![Pipeline Inspector on the default session](specs/features/m6-pipeline-inspector/screenshots/subject08-1440.png)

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

Tests also need Node 20 or later on the `PATH`.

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
