from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapter.postgres.mappers import to_chunk_model, to_document_chunk
from app.adapter.postgres.models import DocumentChunkModel
from app.application.ports.vector_store import VectorStore
from app.domain.document_chunk import EmbeddedChunk, RetrievedChunk


class PgVectorStore(VectorStore):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def replace_document_chunks(self, document_id: UUID, chunks: list[EmbeddedChunk]) -> None:
        await self._delete_chunks(document_id)
        self._session.add_all(to_chunk_model(chunk) for chunk in chunks)

    async def delete_document_chunks(self, document_id: UUID) -> None:
        await self._delete_chunks(document_id)

    async def search(self, query_vector: tuple[float, ...], limit: int = 5) -> list[RetrievedChunk]:
        distance = DocumentChunkModel.embedding.cosine_distance(list(query_vector))
        stmt = (
            select(DocumentChunkModel, distance.label("distance")).order_by(distance).limit(limit)
        )
        rows = await self._session.execute(stmt)

        return [
            RetrievedChunk(chunk=to_document_chunk(model), distance=float(chunk_distance))
            for model, chunk_distance in rows
        ]

    async def _delete_chunks(self, document_id: UUID) -> None:
        await self._session.execute(
            delete(DocumentChunkModel).where(DocumentChunkModel.document_id == document_id)
        )
