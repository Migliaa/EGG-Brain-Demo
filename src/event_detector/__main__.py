import argparse
import hashlib
import sys
from collections.abc import Sequence
from pathlib import Path

from event_detector.report import build_events, write_events
from schemas import Metrics


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m event_detector",
        description="Detect the events of one session from its metrics.json.",
    )
    parser.add_argument("--metrics", type=Path, required=True, help="metrics.json of the session")
    parser.add_argument("--out", type=Path, required=True, help="output folder")
    options = parser.parse_args(argv)
    try:
        document = options.metrics.read_bytes()
        metrics = Metrics.model_validate_json(document)
        write_events(build_events(metrics, hashlib.sha256(document).hexdigest()), options.out)
    except (OSError, ValueError) as error:
        print(f"event_detector: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
