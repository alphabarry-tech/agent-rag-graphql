from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class TextChunk:
    text: str
    headings: tuple[str, ...] = ()


@dataclass(frozen=True)
class DocumentChunk:
    document_id: UUID
    position: int
    text: str
    headings: tuple[str, ...] = ()


@dataclass(frozen=True)
class EmbeddedChunk:
    chunk: DocumentChunk
    vector: tuple[float, ...]


@dataclass(frozen=True)
class RetrievedChunk:
    chunk: DocumentChunk
    distance: float
