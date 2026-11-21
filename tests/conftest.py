from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from app.adapter.langchain.text_chunker import LangChainTextChunker
from app.application.ports.document_repository import DocumentRepository
from app.application.services.document_index_service import DocumentIndexingService
from app.application.services.knowledge_base_service import KnowledgeBaseService
from app.dependencies import get_service
from app.domain.document_chunk import EmbeddedChunk, RetrievedChunk
from app.domain.knowledge_document import DocumentCriteria, KnowledgeDocument
from app.main import create_app


class InMemoryDocumentRepository(DocumentRepository):
    def __init__(self) -> None:
        self._documents: dict[UUID, KnowledgeDocument] = {}

    async def get(self, entity_id: UUID) -> KnowledgeDocument | None:
        return self._documents.get(entity_id)

    async def save(self, entity: KnowledgeDocument) -> None:
        self._documents[entity.id] = entity

    async def get_by_title(self, title: str) -> KnowledgeDocument | None:
        wanted = title.lower()
        return next((d for d in self._documents.values() if d.title.lower() == wanted), None)

    async def list_documents(
        self,
        *,
        criteria: DocumentCriteria | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[KnowledgeDocument]:
        documents = sorted(self._documents.values(), key=lambda d: d.created_at)
        if criteria is not None and criteria.status is not None:
            documents = [d for d in documents if d.status is criteria.status]
        return documents[offset : offset + limit]


class FakeUnitOfWork:
    async def commit(self) -> None:
        pass

    async def rollback(self) -> None:
        pass


class FakeEmbedder:
    async def embed_documents(self, texts: list[str]) -> list[tuple[float, ...]]:
        return [(1.0, 0.0) for _ in texts]

    async def embed_query(self, text: str) -> tuple[float, ...]:
        return (1.0, 0.0)


class InMemoryVectorStore:
    def __init__(self) -> None:
        self.chunks: dict[UUID, list[EmbeddedChunk]] = {}

    async def replace_document_chunks(self, document_id: UUID, chunks: list[EmbeddedChunk]) -> None:
        self.chunks[document_id] = chunks

    async def delete_document_chunks(self, document_id: UUID) -> None:
        self.chunks.pop(document_id, None)

    async def search(self, query_vector: tuple[float, ...], limit: int = 5) -> list[RetrievedChunk]:
        return []


@pytest.fixture
def client() -> TestClient:
    app = create_app()
    repository = InMemoryDocumentRepository()
    indexer = DocumentIndexingService(LangChainTextChunker(), FakeEmbedder(), InMemoryVectorStore())
    app.dependency_overrides[get_service] = lambda: KnowledgeBaseService(
        repository, FakeUnitOfWork(), indexer
    )

    return TestClient(app)
