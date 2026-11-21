from typing import Protocol

from app.domain.document_chunk import TextChunk


class TextChunker(Protocol):
    def split(self, markdown: str) -> list[TextChunk]: ...
