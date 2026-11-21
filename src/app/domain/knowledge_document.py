from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum, auto
from uuid import UUID, uuid4

from app.domain.exceptions import DocumentArchivedError, InvalidDocumentError

TITLE_MAX_LENGTH = 200


class DocumentCategory(StrEnum):
    RETURNS = auto()
    SHIPPING = auto()
    PAYMENT = auto()
    WARRANTY = auto()
    FAQ = auto()


class DocumentStatus(StrEnum):
    DRAFT = auto()
    PUBLISHED = auto()
    ARCHIVED = auto()


def _utc_now() -> datetime:
    return datetime.now(UTC)


@dataclass
class KnowledgeDocument:
    title: str
    category: DocumentCategory
    content: str
    id: UUID = field(default_factory=uuid4)
    status: DocumentStatus = DocumentStatus.DRAFT  # règle 1 : créé en brouillon
    created_at: datetime = field(default_factory=_utc_now)
    updated_at: datetime = field(default_factory=_utc_now)

    def __post_init__(self) -> None:
        self.title = self.title.strip()
        if not self.title:
            raise InvalidDocumentError("Le titre ne peut pas être vide")
        if len(self.title) > TITLE_MAX_LENGTH:
            raise InvalidDocumentError(
                f"Le titre ne peut pas dépasser {TITLE_MAX_LENGTH} caractères"
            )

    def publish(self) -> None:
        self._ensure_not_archived()
        if not self.content.strip():
            raise InvalidDocumentError("Impossible de publier un document sans contenu")
        self.status = DocumentStatus.PUBLISHED
        self._touch()

    def archive(self) -> None:
        if self.status is DocumentStatus.ARCHIVED:
            return
        self.status = DocumentStatus.ARCHIVED
        self._touch()

    def update_content(self, new_content: str) -> None:
        self._ensure_not_archived()
        if self.status is DocumentStatus.PUBLISHED and not new_content.strip():
            # cohérence avec la règle 3 : un document publié ne peut pas devenir vide
            raise InvalidDocumentError("Un document publié ne peut pas avoir un contenu vide")
        self.content = new_content
        self._touch()

    @property
    def is_searchable(self) -> bool:
        """Règle 6 : seuls les documents publiés sont visibles par l'agent RAG."""
        return self.status is DocumentStatus.PUBLISHED

    # --- Méthodes internes (préfixe _ = usage privé à la classe) ----------

    def _ensure_not_archived(self) -> None:
        if self.status is DocumentStatus.ARCHIVED:
            raise DocumentArchivedError(
                f"Le document '{self.title}' est archivé et ne peut plus être modifié"
            )

    def _touch(self) -> None:
        self.updated_at = _utc_now()


@dataclass(frozen=True)
class DocumentCriteria:
    """Critères de recherche. None = pas de filtre sur ce critère."""

    category: DocumentCategory | None = None
    status: DocumentStatus | None = None
    title_contains: str | None = None
