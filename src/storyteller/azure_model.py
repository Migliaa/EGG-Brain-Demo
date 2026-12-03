import os
from collections.abc import Mapping
from pathlib import Path
from typing import Self
from urllib.parse import urlsplit

from dotenv import dotenv_values
from openai import APIStatusError, OpenAI, OpenAIError
from openai.types.chat import ChatCompletion
from pydantic import ValidationError

from schemas import StoryDraft
from storyteller.model import ModelReply, StoryModelError, StoryRequest

ENDPOINT = "AZURE_OPENAI_ENDPOINT"
API_KEY = "AZURE_OPENAI_API_KEY"
DEPLOYMENT = "AZURE_OPENAI_DEPLOYMENT"
ENV_FILE = Path(__file__).resolve().parents[2] / ".env"
V1_PATH = "/openai/v1"
SDK_HEADERS = "OPENAI_CUSTOM_HEADERS"


def read_settings(environ: Mapping[str, str], env_file: Path) -> Mapping[str, str]:
    if not env_file.is_file():
        return environ
    declared = dotenv_values(env_file, encoding="utf-8-sig", interpolate=False)
    return {name: declared.get(name) or "" for name in (ENDPOINT, API_KEY, DEPLOYMENT)}


def _setting(environ: Mapping[str, str], name: str) -> str:
    value = environ.get(name, "").strip()
    if not value:
        raise StoryModelError(f"set {name} in .env, or in the environment if there is no .env")
    return value


def _is_resource_url(endpoint: str) -> bool:
    if not (endpoint.isascii() and endpoint.isprintable()) or " " in endpoint:
        return False
    try:
        parts = urlsplit(endpoint)
        _ = parts.port
    except ValueError:
        return False
    return parts.scheme == "https" and bool(parts.hostname) and not (parts.query or parts.fragment)


def _read_reply(completion: object) -> ModelReply:
    if not isinstance(completion, ChatCompletion) or not completion.choices:
        raise StoryModelError("the service did not return a chat completion")
    choice = completion.choices[0]
    if choice.message.refusal:
        raise StoryModelError("the model refused to write the story")
    if choice.finish_reason == "content_filter":
        raise StoryModelError("the reply was stopped by the content filter")
    if choice.finish_reason != "stop":
        raise StoryModelError(f"the reply is incomplete: finish reason {choice.finish_reason}")
    try:
        draft = StoryDraft.model_validate_json(choice.message.content or "")
    except ValidationError:
        raise StoryModelError("the reply does not match the story schema") from None
    if not completion.model:
        raise StoryModelError("the service did not name the model that replied")
    return ModelReply(draft, completion.model)


class AzureStoryModel:
    def __init__(self, client: OpenAI, deployment: str) -> None:
        self.client = client
        self._deployment = deployment

    @classmethod
    def from_environment(cls, environ: Mapping[str, str]) -> Self:
        endpoint = _setting(environ, ENDPOINT)
        if not _is_resource_url(endpoint):
            raise StoryModelError(f"{ENDPOINT} must be an https resource URL")
        key = _setting(environ, API_KEY)
        if not (key.isascii() and key.isprintable()):
            raise StoryModelError(f"{API_KEY} must hold printable ASCII characters only")
        deployment = _setting(environ, DEPLOYMENT)
        if SDK_HEADERS in os.environ:
            raise StoryModelError(f"unset {SDK_HEADERS}: the SDK would add it to every request")
        resource = endpoint.rstrip("/").removesuffix(V1_PATH)
        client = OpenAI(api_key=key, base_url=f"{resource}{V1_PATH}/")
        client.organization = client.project = None
        return cls(client, deployment)

    def draft(self, request: StoryRequest) -> ModelReply:
        try:
            completion = self.client.chat.completions.create(
                model=self._deployment,
                messages=[
                    {"role": "system", "content": request.system},
                    {"role": "user", "content": request.brief},
                ],
                response_format={
                    "type": "json_schema",
                    "json_schema": {
                        "name": "story_draft",
                        "strict": True,
                        "schema": StoryDraft.model_json_schema(),
                    },
                },
            )
        except APIStatusError as error:
            raise StoryModelError(
                f"{type(error).__name__}, status {error.status_code}, code {error.code}"
            ) from None
        except OpenAIError as error:
            raise StoryModelError(f"the request failed: {type(error).__name__}") from None
        return _read_reply(completion)
