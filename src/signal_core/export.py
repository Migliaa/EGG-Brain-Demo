from pathlib import Path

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


def write_artifacts(metrics: Metrics, preview: SignalPreview, out_dir: Path) -> None:
    documents = {
        "metrics.json": metrics.model_dump_json(indent=2),
        "signal_preview.json": preview.model_dump_json(),
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    for file_name, document in documents.items():
        (out_dir / file_name).write_bytes(f"{document}\n".encode())
