from dataclasses import dataclass
from enum import StrEnum, auto

from app.domain.document_chunk import RetrievedChunk


class ChatRole(StrEnum):
    USER = auto()
    ASSISTANT = auto()


@dataclass(frozen=True)
class ChatMessage:
    role: ChatRole
    content: str


@dataclass
class SupportAnswer:
    text: str
    sources: tuple[RetrievedChunk, ...]
