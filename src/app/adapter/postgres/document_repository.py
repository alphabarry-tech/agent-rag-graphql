from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapter.postgres.mappers import to_entity, to_model
from app.adapter.postgres.models import DocumentModel
from app.application.ports.document_repository import DocumentRepository
from app.domain.exceptions import DocumentAlreadyExistsError
from app.domain.knowledge_document import DocumentCriteria, KnowledgeDocument


class PostgresDocumentRepository(DocumentRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self, entity_id: UUID) -> KnowledgeDocument | None:
        model = await self._session.get(DocumentModel, entity_id)
        return to_entity(model) if model is not None else None

    async def save(self, entity: KnowledgeDocument) -> None:
        await self._session.merge(to_model(entity))
        try:
            await self._session.flush()
        except IntegrityError as exc:
            raise DocumentAlreadyExistsError(entity.title) from exc

    async def get_by_title(self, title: str) -> KnowledgeDocument | None:
        stmt = select(DocumentModel).where(func.lower(DocumentModel.title) == title.lower())
        model = await self._session.scalar(stmt)
        return to_entity(model) if model is not None else None

    async def list_documents(
        self,
        *,
        criteria: DocumentCriteria | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[KnowledgeDocument]:
        stmt = select(DocumentModel)

        if criteria is not None:
            if criteria.category is not None:
                stmt = stmt.where(DocumentModel.category == criteria.category.value)
            if criteria.status is not None:
                stmt = stmt.where(DocumentModel.status == criteria.status.value)
            if criteria.title_contains is not None:
                stmt = stmt.where(
                    DocumentModel.title.icontains(criteria.title_contains, autoescape=True)
                )

        stmt = stmt.order_by(DocumentModel.created_at).offset(offset).limit(limit)

        models = await self._session.scalars(stmt)

        return [to_entity(m) for m in models]
