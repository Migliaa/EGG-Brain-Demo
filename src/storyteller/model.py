from dataclasses import dataclass
from typing import Protocol

from schemas import StoryDraft


@dataclass(frozen=True)
class StoryRequest:
    system: str
    brief: str


@dataclass(frozen=True)
class ModelReply:
    draft: StoryDraft
    served_model: str


class StoryModelError(ValueError):
    pass


class StoryModel(Protocol):
    def draft(self, request: StoryRequest) -> ModelReply: ...
