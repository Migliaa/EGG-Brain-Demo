from collections.abc import Callable, Mapping
from pathlib import Path

import pytest

from schemas import Story
from storyteller import azure_model
from storyteller.__main__ import main
from storyteller.model import ModelReply, StoryModel, StoryModelError, StoryRequest
from synthetic_events import StubModel, shift_and_peak
from test_story_azure import FakeClient, completion, service_error

FILES = ["story.coach.json", "story.researcher.json"]
NO_ENV_FILE = Path(__file__).with_name("absent.env")


def connect_to(model: StoryModel) -> Callable[[Mapping[str, str]], StoryModel]:
    def connect(environ: Mapping[str, str]) -> StoryModel:
        return model

    return connect


def write_events_file(folder: Path) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "events.json"
    path.write_bytes(shift_and_peak().model_dump_json().encode())
    return path


def arguments(events: Path, out: Path) -> list[str]:
    return ["--events", str(events), "--out", str(out)]


def test_story_is_built_from_events_json_alone(tmp_path: Path) -> None:
    events = write_events_file(tmp_path / "session")

    status = main(arguments(events, events.parent), connect_to(StubModel()), NO_ENV_FILE)

    assert status == 0
    assert sorted(path.name for path in events.parent.iterdir()) == ["events.json", *FILES]
    for name in FILES:
        story = Story.model_validate_json((events.parent / name).read_bytes())
        assert story.profile == name.split(".")[1]


def test_one_profile_can_be_requested(tmp_path: Path) -> None:
    events = write_events_file(tmp_path)

    options = [*arguments(events, tmp_path / "out"), "--profile", "coach"]

    status = main(options, connect_to(StubModel()), NO_ENV_FILE)

    assert status == 0
    assert [path.name for path in (tmp_path / "out").iterdir()] == ["story.coach.json"]


class SecondProfileFails(StubModel):
    def __init__(self, failure: str) -> None:
        super().__init__()
        self.failure = failure

    def draft(self, request: StoryRequest) -> ModelReply:
        if self.requests:
            if self.failure == "model error":
                raise StoryModelError("the model refused")
            self.narrative = "A diagnosis."
        return super().draft(request)


@pytest.mark.parametrize(
    "failure", ["missing input", "invalid input", "model error", "refused draft", "failed rename"]
)
def test_failed_generation_keeps_the_previous_stories(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    failure: str,
) -> None:
    events = write_events_file(tmp_path / "input")
    if failure == "missing input":
        events.unlink()
    if failure == "invalid input":
        events.write_bytes(b'{"schema_version": 1}')
    out = tmp_path / "out"
    out.mkdir()
    for name in FILES:
        (out / name).write_bytes(b"previous story")
    if failure == "failed rename":
        replace = Path.replace

        def refuse_coach(source: Path, target: Path) -> Path:
            if target.name == "story.coach.json":
                raise PermissionError(f"cannot replace {target.name}")
            return replace(source, target)

        monkeypatch.setattr(Path, "replace", refuse_coach)
    model = StubModel() if failure == "failed rename" else SecondProfileFails(failure)

    status = main(arguments(events, out), connect_to(model), NO_ENV_FILE)

    assert status == 1
    assert "storyteller:" in capsys.readouterr().err
    assert sorted(path.name for path in out.iterdir()) == FILES
    assert all((out / name).read_bytes() == b"previous story" for name in FILES)


def test_failed_first_publication_leaves_no_story(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    events = write_events_file(tmp_path / "input")
    replace = Path.replace

    def refuse_coach(source: Path, target: Path) -> Path:
        if target.name == "story.coach.json":
            raise PermissionError(f"cannot replace {target.name}")
        return replace(source, target)

    monkeypatch.setattr(Path, "replace", refuse_coach)

    status = main(arguments(events, tmp_path / "out"), connect_to(StubModel()), NO_ENV_FILE)

    assert status == 1
    assert list((tmp_path / "out").iterdir()) == []


def test_failed_restore_keeps_the_previous_stories_on_disk(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    events = write_events_file(tmp_path / "input")
    out = tmp_path / "out"
    out.mkdir()
    for name in FILES:
        (out / name).write_bytes(f"previous {name}".encode())
    replace = Path.replace
    refused: list[Path] = []

    def fail_from_the_second_story(source: Path, target: Path) -> Path:
        if refused or target.name == "story.coach.json":
            refused.append(source)
            raise OSError(f"no space left for {target.name}")
        return replace(source, target)

    write_bytes = Path.write_bytes

    def truncate_published_files(target: Path, data: bytes) -> int:
        if target.parent != out:
            return write_bytes(target, data)
        write_bytes(target, b"")
        raise OSError(f"no space left for {target.name}")

    monkeypatch.setattr(Path, "replace", fail_from_the_second_story)
    monkeypatch.setattr(Path, "write_bytes", truncate_published_files)

    status = main(arguments(events, out), connect_to(StubModel()), NO_ENV_FILE)

    (backups,) = [path for path in out.iterdir() if path.is_dir()]
    assert status == 1
    assert str(backups) in capsys.readouterr().err
    assert (backups / "story.researcher.json").read_bytes() == b"previous story.researcher.json"
    assert (out / "story.coach.json").read_bytes() == b"previous story.coach.json"


MARKERS = {
    "AZURE_OPENAI_ENDPOINT": "https://endpoint-marker.example",
    "AZURE_OPENAI_API_KEY": "key-marker",
    "AZURE_OPENAI_DEPLOYMENT": "deployment-marker",
}


@pytest.mark.parametrize("source", ["environment", "env file"])
@pytest.mark.parametrize("outcome", ["success", "service error", "unusable reply"])
def test_connection_settings_never_reach_messages_or_stories(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    outcome: str,
    source: str,
) -> None:
    env_file = tmp_path / ".env"
    if source == "env file":
        env_file.write_text("".join(f"{name}={value}\n" for name, value in MARKERS.items()))
    for name, value in MARKERS.items():
        monkeypatch.setenv(name, value if source == "environment" else "inherited-marker")
    events = write_events_file(tmp_path)
    draft = (
        '{"chapters": [{"chapter_id": "ch-01", "title": "A", "narrative": "It may."},'
        ' {"chapter_id": "ch-02", "title": "B", "narrative": "It may."}]}'
    )
    echo = " ".join(MARKERS.values())
    replies = {
        "success": completion(content=draft),
        "service error": service_error(404, "DeploymentNotFound", echo),
        "unusable reply": completion(content=echo),
    }
    client = FakeClient(replies[outcome])
    connections: list[dict[str, str]] = []

    def open_client(**settings: str) -> FakeClient:
        connections.append(settings)
        return client

    monkeypatch.setattr(azure_model, "OpenAI", open_client)

    status = main(arguments(events, tmp_path / "out"), env_file=env_file)

    captured = capsys.readouterr()
    written = [path.read_text(encoding="utf-8") for path in tmp_path.glob("out/*.json")]
    assert client.calls
    assert connections[0]["api_key"] == "key-marker"
    assert status == (0 if outcome == "success" else 1)
    assert len(written) == (2 if outcome == "success" else 0)
    for value in (*MARKERS.values(), "marker"):
        assert value not in captured.out + captured.err + "".join(written)
