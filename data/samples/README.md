# Demo sessions

Three independent sessions, one per subject, each made of the last 60 s of rest and the first 60 s of
mental arithmetic. Each folder holds `metrics.json` and `signal_preview.json`.

| Folder | Role | Why this subject | Windows flagged for artifacts |
|---|---|---|---|
| `Subject08` | default | clear workload rise and no flagged window; selected on this result, so it says nothing about the typical response | 0 of 23 |
| `Subject05` | low variation | modest workload rise and flat engagement, so the default is not read as typical | 0 of 23 |
| `Subject01` | many artifacts | exercises signal-quality handling; its workload and engagement come mostly from flagged windows | 14 of 23 |

The source recordings were already cleaned by their authors, so the `raw` traces are the released
signal, not the electrode signal.

## Regenerate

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
  done
)
```

The block stops at the first command that fails.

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
