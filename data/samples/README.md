# Demo sessions

Three independent sessions, one per subject, each made of the last 60 s of rest and the first 60 s of
mental arithmetic. Each folder holds `metrics.json`, `signal_preview.json`, `events.json`,
`story.researcher.json`, `story.coach.json` and one `eval_report.<profile>.json` per story.

| Folder | Role | Why this subject | Windows flagged for artifacts |
|---|---|---|---|
| `Subject08` | default | clear workload rise and no flagged window; selected on this result, so it says nothing about the typical response | 0 of 23 |
| `Subject05` | low variation | modest workload rise and flat engagement, so the default is not read as typical | 0 of 23 |
| `Subject01` | many artifacts | exercises signal-quality handling; its workload and engagement come mostly from flagged windows | 14 of 23 |

## Detected events

| Folder | Session status | Events in `events.json` |
|---|---|---|
| `Subject08` | `ok` | state transition of workload at 60 s (45–75 s) and workload peak 60–120 s, both parietal, high confidence |
| `Subject05` | `ok` | none: two isolated windows cross the threshold and no two consecutive ones do |
| `Subject01` | `low_quality`, 4 of 11 clean windows in rest and in task | workload peaks 70–85 s and 90–105 s, frontal, low confidence |

The transition at 60 s falls where the two recordings are spliced, and it describes the same rise as
the peak that follows it. The baseline of `Subject01` rests on four overlapping windows that cover
30 s of signal. No session contains an engagement drop.

The source recordings were already cleaned by their authors, so the `raw` traces are the released
signal, not the electrode signal.

## Stories

Each session has one story per reader profile, written by a model deployed on Azure AI Foundry from
`events.json` alone; the model and prompt version are recorded in each file. Chapters, evidence
references and notices come from code, titles and narratives from the model.

| Folder | Chapters | Events cited |
|---|---|---|
| `Subject08` | 0–45 s, 45–120 s | both, in the second chapter |
| `Subject05` | 0–60 s, 60–120 s | none |
| `Subject01` | 0–60 s, 70–85 s, 90–105 s, with a reliability notice | one in each of the last two |

To write them again, fill `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_KEY` and
`AZURE_OPENAI_DEPLOYMENT` in a `.env` file at the repository root, which Git ignores, then run:

```bash
for subject in Subject08 Subject05 Subject01; do
  python -m storyteller --events "data/samples/${subject}/events.json" --out "data/samples/${subject}"
done
```

The deployment must support strict structured outputs. The prose changes from run to run, so the
committed stories can be checked against their events but not reproduced byte for byte.

## Grounding reports

Each `eval_report.<profile>.json` holds the verdict of the grounding gate on one story, how many
values, times, event ids and evidence references it checked, and every violation. The six committed
reports are `pass`: the numbers, times and event references of each story are supported by its
chapter in `events.json`, and the story rules hold. A `pass` says nothing about meaning, register,
direction of a change or over-interpretation.

The reports are rebuilt offline, byte for byte, from the committed events and stories:

```bash
for subject in Subject08 Subject05 Subject01; do
  python -m evals --session "data/samples/${subject}"
done
```

The command exits with 0 when every verdict is `pass`, 1 when it wrote a `fail`, and 2 when it could
not complete, leaving the previous reports.

## Regenerate signals and events

From the repository root, with the project installed in the virtualenv:

```bash
(
  set -e
  mkdir -p data/raw
  for subject in Subject08 Subject05 Subject01; do
    for part in 1 2; do
      curl -fo "data/raw/${subject}_${part}.edf" \
        "https://physionet.org/files/eegmat/1.0.0/${subject}_${part}.edf"
    done
    python -m signal_core --rest "data/raw/${subject}_1.edf" --task "data/raw/${subject}_2.edf" \
      --subject "$subject" --out "data/samples/${subject}"
    python -m event_detector --metrics "data/samples/${subject}/metrics.json"       --out "data/samples/${subject}"
  done
)
```

The block stops at the first command that fails. The events alone can be rebuilt from the committed
`metrics.json`, without downloading the recordings, with the `event_detector` command.

The SHA-256 of each source file is recorded in `metrics.json` and listed by PhysioNet in
[`SHA256SUMS.txt`](https://physionet.org/files/eegmat/1.0.0/SHA256SUMS.txt).

## Attribution

Derived from [EEG During Mental Arithmetic Tasks v1.0.0](https://physionet.org/content/eegmat/1.0.0/)
(PhysioNet, <https://doi.org/10.13026/C2JQ1P>), made available under the
[Open Data Commons Attribution License v1.0](https://opendatacommons.org/licenses/by/1-0/).

- Zyma I, Tukaev S, Seleznov I, Kiyono K, Popov A, Chernykh M, Shpenkov O. Electroencephalograms
  during Mental Arithmetic Task Performance. *Data*. 2019; 4(1):14.
  <https://doi.org/10.3390/data4010014>
- Pollard T, Moody BE, Lehman L, Gow B, Fernandes C, Xie C, Johnson A, Mark RG, Heldt T. PhysioNet
  as a global platform for biomedical research. *Nature Health*. 2026.
  <https://doi.org/10.1038/s44360-026-00096-z>
