"""Cas d'usage de la base de connaissances (politiques de retour, livraison, FAQ...).

Le service ORCHESTRE : charger -> vérifier -> déléguer à l'entité -> persister -> renvoyer.
Il ne connaît que le domaine et les ports : aucun import de FastAPI, Pydantic,
Strawberry, ni d'adaptateur concret.
"""

from uuid import UUID

from app.application.ports.document_repository import DocumentRepository
from app.application.ports.unit_of_work import UnitOfWork
from app.application.services.document_index_service import DocumentIndexingService
from app.domain.exceptions import DocumentAlreadyExistsError, DocumentNotFoundError
from app.domain.knowledge_document import DocumentCategory, DocumentCriteria, KnowledgeDocument


class KnowledgeBaseService:
    def __init__(
        self, repository: DocumentRepository, uow: UnitOfWork, indexer: DocumentIndexingService
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._indexer = indexer

    # --- Écriture ----------------------------------------------------------

    async def create_document(
        self, *, title: str, category: DocumentCategory, content: str
    ) -> KnowledgeDocument:
        document = KnowledgeDocument(title=title, category=category, content=content)

        if await self._repository.get_by_title(document.title) is not None:
            raise DocumentAlreadyExistsError(document.title)

        await self._repository.save(document)
        await self._uow.commit()
        return document

    async def update_content(self, document_id: UUID, new_content: str) -> KnowledgeDocument:
        document = await self.get_document(document_id)
        document.update_content(new_content)
        if document.is_searchable:
            await self._indexer.index_document(document)
        await self._repository.save(document)
        await self._uow.commit()
        return document

    async def publish_document(self, document_id: UUID) -> KnowledgeDocument:
        document = await self.get_document(document_id)
        document.publish()
        await self._indexer.index_document(document)
        await self._repository.save(document)
        await self._uow.commit()
        return document

    async def archive_document(self, document_id: UUID) -> KnowledgeDocument:
        document = await self.get_document(document_id)
        document.archive()
        await self._indexer.remove_document(document)
        await self._repository.save(document)
        await self._uow.commit()
        return document

    async def get_document(self, document_id: UUID) -> KnowledgeDocument:
        """Contrairement au repository, le service ne renvoie jamais None."""
        document = await self._repository.get(document_id)
        if document is None:
            raise DocumentNotFoundError(document_id)
        return document

    async def list_documents(
        self,
        *,
        criteria: DocumentCriteria | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[KnowledgeDocument]:
        return await self._repository.list_documents(criteria=criteria, limit=limit, offset=offset)
