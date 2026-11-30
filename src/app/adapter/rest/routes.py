from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, status

from app.adapter.rest.schemas import (
    DocumentContentUpdateRequest,
    DocumentCreateRequest,
    DocumentResponse,
)
<<<<<<< HEAD
from app.dependencies import ServiceDep,SupportChatServiceDep
=======
from app.dependencies import ServiceDep
>>>>>>> 02dbd83 (Base de connaissance, RAG, boutique et migration Alembic)
from app.domain.knowledge_document import (
    DocumentCategory,
    DocumentCriteria,
    DocumentStatus,
    KnowledgeDocument,
)

router = APIRouter(prefix="/documents", tags=["documents"])


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(document_id: UUID, service: ServiceDep) -> KnowledgeDocument:
    return await service.get_document(document_id)


@router.post("", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def create_document(body: DocumentCreateRequest, service: ServiceDep) -> KnowledgeDocument:
    return await service.create_document(
        title=body.title, category=body.category, content=body.content
    )


@router.get("", response_model=list[DocumentResponse])
async def list_documents(
    service: ServiceDep,
    category: DocumentCategory | None = None,
    status: DocumentStatus | None = None,
    title_contains: str | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[KnowledgeDocument]:
    criteria = DocumentCriteria(
        category=category,
        status=status,
        title_contains=title_contains,
    )
    return await service.list_documents(criteria=criteria, limit=limit, offset=offset)


@router.put("/{document_id}/content", response_model=DocumentResponse)
async def update_content(
    document_id: UUID,
    body: DocumentContentUpdateRequest,
    service: ServiceDep,
) -> KnowledgeDocument:
    return await service.update_content(document_id, body.content)


@router.post("/{document_id}/publish", response_model=DocumentResponse)
async def publish(document_id: UUID, service: ServiceDep) -> KnowledgeDocument:
    return await service.publish_document(document_id)


@router.post("/{document_id}/archive", response_model=DocumentResponse)
async def archive(document_id: UUID, service: ServiceDep) -> KnowledgeDocument:
<<<<<<< HEAD
    return await service.archive_document(document_id)
=======
    return await service.archive_document(document_id)
>>>>>>> 02dbd83 (Base de connaissance, RAG, boutique et migration Alembic)
