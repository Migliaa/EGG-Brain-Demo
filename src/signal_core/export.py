from collections.abc import Iterable
from pathlib import Path
from tempfile import TemporaryDirectory

from schemas import (
    CHANNELS,
    PREVIEW_RATE_HZ,
    SEGMENT_S,
    SESSION_S,
    Metrics,
    PreviewChannels,
    SignalPreview,
)
from signal_core.session import Session


def build_preview(session: Session) -> SignalPreview:
    traces = {
        name: {
            "raw": session.raw_preview_uv[CHANNELS.index(name)].tolist(),
            "filtered": session.filtered_preview_uv[CHANNELS.index(name)].tolist(),
        }
        for name in PreviewChannels.model_fields
    }
    return SignalPreview.model_validate(
        {
            "schema_version": 1,
            "subject_id": session.subject_id,
            "sampling_rate_hz": PREVIEW_RATE_HZ,
            "duration_s": SESSION_S,
            "boundary_s": SEGMENT_S,
            "unit": "uV",
            "channels": traces,
        }
    )


def _publish(staging: Path, out_dir: Path, file_names: Iterable[str]) -> None:
    replaced: dict[Path, bytes | None] = {}
    try:
        for file_name in file_names:
            target = out_dir / file_name
            previous = target.read_bytes() if target.exists() else None
            (staging / file_name).replace(target)
            replaced[target] = previous
    except OSError:
        for target, previous in replaced.items():
            if previous is None:
                target.unlink()
            else:
                target.write_bytes(previous)
        raise


def write_artifacts(metrics: Metrics, preview: SignalPreview, out_dir: Path) -> None:
    documents = {
        "metrics.json": metrics.model_dump_json(indent=2),
        "signal_preview.json": preview.model_dump_json(),
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out_dir) as folder:
        for file_name, document in documents.items():
            (Path(folder) / file_name).write_bytes(f"{document}\n".encode())
        _publish(Path(folder), out_dir, documents)
