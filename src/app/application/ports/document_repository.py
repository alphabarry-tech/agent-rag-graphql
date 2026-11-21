"""Ports sortants : ce dont l'application a besoin du monde extérieur.

Ils sont définis en types du domaine uniquement. Les adaptateurs
(mémoire, PostgreSQL...) les implémentent.
"""

from typing import Protocol
from uuid import UUID

from app.application.ports.repository import Repository
from app.domain.knowledge_document import DocumentCriteria, KnowledgeDocument


class DocumentRepository(Repository[KnowledgeDocument, UUID], Protocol):
    """Besoins spécifiques aux documents de la base de connaissances."""

    async def get_by_title(self, title: str) -> KnowledgeDocument | None: ...
    async def list_documents(
        self,
        *,
        criteria: DocumentCriteria | None = None,  # None = aucun filtre
        limit: int = 50,
        offset: int = 0,
    ) -> list[KnowledgeDocument]: ...
