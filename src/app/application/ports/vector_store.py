from typing import Protocol
from uuid import UUID

from app.domain.document_chunk import EmbeddedChunk, RetrievedChunk


class VectorStore(Protocol):
    async def replace_document_chunks(
        self, document_id: UUID, chunks: list[EmbeddedChunk]
    ) -> None: ...

    async def delete_document_chunks(self, document_id: UUID) -> None: ...

    async def search(
        self, query_vector: tuple[float, ...], limit: int = 5
    ) -> list[RetrievedChunk]: ...
