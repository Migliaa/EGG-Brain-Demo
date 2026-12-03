import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from signal_core.export import build_preview, write_artifacts
from signal_core.ingest import load_recording
from signal_core.metrics import compute_metrics
from signal_core.session import build_session


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m signal_core",
        description="Build one 120 s session from a rest and an arithmetic recording.",
    )
    parser.add_argument("--rest", type=Path, required=True, help="rest .edf file")
    parser.add_argument("--task", type=Path, required=True, help="mental arithmetic .edf file")
    parser.add_argument("--subject", required=True, help="subject identifier written in the JSON")
    parser.add_argument("--out", type=Path, required=True, help="output folder")
    options = parser.parse_args(argv)
    try:
        session = build_session(
            options.subject, load_recording(options.rest), load_recording(options.task)
        )
        write_artifacts(compute_metrics(session), build_preview(session), options.out)
    except (OSError, ValueError) as error:
        print(f"signal_core: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
