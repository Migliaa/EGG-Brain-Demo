import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import httpx2
import openai
import pytest
from openai import OpenAI
from openai.types.chat import ChatCompletion

from storyteller.azure_model import AzureStoryModel, read_settings
from storyteller.model import StoryModelError, StoryRequest

DRAFT = {"chapters": [{"chapter_id": "ch-01", "title": "A title", "narrative": "It may."}]}
REQUEST = StoryRequest(system="rules", brief="{}")
SETTINGS = {
    "AZURE_OPENAI_ENDPOINT": "https://resource.example/",
    "AZURE_OPENAI_API_KEY": "key-value",
    "AZURE_OPENAI_DEPLOYMENT": "deployment-value",
}


class FakeClient:
    def __init__(self, outcome: object) -> None:
        self.outcome = outcome
        self.calls: list[dict[str, Any]] = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

    def create(self, **arguments: Any) -> object:
        self.calls.append(arguments)
        if isinstance(self.outcome, Exception):
            raise self.outcome
        return self.outcome


def completion(
    content: str | None = json.dumps(DRAFT),
    finish_reason: str = "stop",
    refusal: str | None = None,
) -> ChatCompletion:
    message = {"role": "assistant", "content": content, "refusal": refusal}
    return ChatCompletion.model_validate(
        {
            "id": "reply",
            "object": "chat.completion",
            "created": 0,
            "model": "served-model-1",
            "choices": [{"index": 0, "finish_reason": finish_reason, "message": message}],
        }
    )


def service_error(status: int, code: str, message: str) -> openai.APIStatusError:
    request = httpx2.Request("POST", "https://resource.example/openai/v1/chat/completions")
    return openai.BadRequestError(
        message,
        response=httpx2.Response(status, request=request),
        body={"code": code, "message": message},
    )


def model_over(client: FakeClient) -> AzureStoryModel:
    return AzureStoryModel(cast(OpenAI, client), "deployment-value")


UNUSABLE = {
    "refusal": (completion(content=None, refusal="I will not"), "refused"),
    "content filter": (completion(finish_reason="content_filter"), "content filter"),
    "truncation": (completion(finish_reason="length"), "length"),
    "invalid JSON": (completion(content="{"), "schema"),
    "other shape": (completion(content='{"chapters": [{}]}'), "schema"),
    "no content": (completion(content=None), "schema"),
    "not a completion": ("<html></html>", "completion"),
    "API error": (
        service_error(400, "content_filter", "secret detail"),
        "BadRequestError, status 400, code content_filter",
    ),
    "no connection": (
        openai.APIConnectionError(request=httpx2.Request("POST", "https://resource.example")),
        "APIConnectionError",
    ),
}


@pytest.mark.parametrize("case", UNUSABLE)
def test_unusable_model_reply_is_an_error(case: str) -> None:
    outcome, expected = UNUSABLE[case]

    with pytest.raises(StoryModelError, match=expected) as failure:
        model_over(FakeClient(outcome)).draft(REQUEST)

    assert "secret detail" not in str(failure.value)
    assert failure.value.__suppress_context__ or failure.value.__context__ is None


def test_usable_reply_records_the_served_model() -> None:
    reply = model_over(FakeClient(completion())).draft(REQUEST)

    assert reply.served_model == "served-model-1"
    assert reply.draft.model_dump() == DRAFT


def schema_nodes(value: object) -> list[dict[str, Any]]:
    if isinstance(value, dict):
        return [value, *(node for item in value.values() for node in schema_nodes(item))]
    if isinstance(value, list):
        return [node for item in value for node in schema_nodes(item)]
    return []


def test_model_is_asked_for_a_strict_schema() -> None:
    client = FakeClient(completion())

    model_over(client).draft(REQUEST)

    (call,) = client.calls
    assert set(call) == {"model", "messages", "response_format"}
    assert call["model"] == "deployment-value"
    assert [message["content"] for message in call["messages"]] == ["rules", "{}"]
    assert [message["role"] for message in call["messages"]] == ["system", "user"]
    response_format = call["response_format"]
    assert response_format["type"] == "json_schema"
    assert response_format["json_schema"]["strict"] is True
    nodes = schema_nodes(response_format["json_schema"]["schema"])
    objects = [node for node in nodes if node.get("type") == "object"]
    assert len(objects) == 2
    for node in objects:
        assert node["additionalProperties"] is False
        assert node["required"] == list(node["properties"])
    assert not any({"minLength", "maxLength"} & set(node) for node in nodes)


@pytest.mark.parametrize("name", SETTINGS)
@pytest.mark.parametrize("value", [None, "  "])
def test_connection_settings_come_from_the_environment(name: str, value: str | None) -> None:
    environment = {key: text for key, text in SETTINGS.items() if key != name}
    if value is not None:
        environment[name] = value

    with pytest.raises(StoryModelError, match=name):
        AzureStoryModel.from_environment(environment)


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("AZURE_OPENAI_ENDPOINT", "http://resource.example"),
        ("AZURE_OPENAI_ENDPOINT", "resource.example"),
        ("AZURE_OPENAI_ENDPOINT", "https://"),
        ("AZURE_OPENAI_ENDPOINT", "https://resource.example:port"),
        ("AZURE_OPENAI_ENDPOINT", "https://resource.example/?api-version=1"),
        ("AZURE_OPENAI_ENDPOINT", "https://resource .example"),
        ("AZURE_OPENAI_API_KEY", "chiave-è"),
    ],
)
def test_unusable_connection_setting_is_refused_by_name(name: str, value: str) -> None:
    with pytest.raises(StoryModelError, match=name) as failure:
        AzureStoryModel.from_environment(SETTINGS | {name: value})

    assert value not in str(failure.value)


@pytest.mark.parametrize(
    "endpoint",
    [
        "https://resource.example",
        "https://resource.example/",
        "https://resource.example/openai/v1",
        "https://resource.example/openai/v1/",
    ],
)
def test_client_targets_the_v1_api_of_the_endpoint(endpoint: str) -> None:
    model = AzureStoryModel.from_environment(SETTINGS | {"AZURE_OPENAI_ENDPOINT": endpoint})

    assert str(model.client.base_url) == "https://resource.example/openai/v1/"
    assert model.client.api_key == "key-value"


def test_env_file_replaces_inherited_connection_settings(tmp_path: Path) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text(
        "AZURE_OPENAI_ENDPOINT=https://project.example\nAZURE_OPENAI_API_KEY=project-${HOME}\n",
        encoding="utf-8-sig",
    )

    settings = read_settings(SETTINGS, env_file)

    assert settings == {
        "AZURE_OPENAI_ENDPOINT": "https://project.example",
        "AZURE_OPENAI_API_KEY": "project-${HOME}",
        "AZURE_OPENAI_DEPLOYMENT": "",
    }
    with pytest.raises(StoryModelError, match="AZURE_OPENAI_DEPLOYMENT"):
        AzureStoryModel.from_environment(settings)


def test_client_ignores_the_organization_and_project_of_the_machine(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("OPENAI_ORG_ID", "other-organization")
    monkeypatch.setenv("OPENAI_PROJECT_ID", "other-project")

    model = AzureStoryModel.from_environment(SETTINGS)

    assert "other-" not in str(model.client.default_headers)


def test_headers_injected_by_the_machine_stop_the_run(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENAI_CUSTOM_HEADERS", "Authorization: Bearer other-token")

    with pytest.raises(StoryModelError, match="OPENAI_CUSTOM_HEADERS") as failure:
        AzureStoryModel.from_environment(SETTINGS)

    assert "other-token" not in str(failure.value)


def test_environment_is_used_without_an_env_file(tmp_path: Path) -> None:
    assert read_settings(SETTINGS, tmp_path / ".env") == SETTINGS
