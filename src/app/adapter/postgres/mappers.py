from app.adapter.postgres.models import DocumentChunkModel, DocumentModel
from app.domain.document_chunk import DocumentChunk, EmbeddedChunk
from app.domain.knowledge_document import DocumentCategory, DocumentStatus, KnowledgeDocument


def to_entity(model: DocumentModel) -> KnowledgeDocument:
    return KnowledgeDocument(
        id=model.id,
        title=model.title,
        content=model.content,
        category=DocumentCategory(model.category),
        status=DocumentStatus(model.status),
        created_at=model.created_at,
        updated_at=model.updated_at,
    )


def to_model(document: KnowledgeDocument) -> DocumentModel:
    return DocumentModel(
        id=document.id,
        content=document.content,
        created_at=document.created_at,
        updated_at=document.updated_at,
        title=document.title,
        status=document.status.value,
        category=document.category.value,
    )


def to_chunk_model(embedded_chunk: EmbeddedChunk) -> DocumentChunkModel:
    chunk = embedded_chunk.chunk
    return DocumentChunkModel(
        document_id=chunk.document_id,
        position=chunk.position,
        text=chunk.text,
        headings=list(chunk.headings),
        embedding=list(embedded_chunk.vector),
    )


def to_document_chunk(model: DocumentChunkModel) -> DocumentChunk:
    return DocumentChunk(
        document_id=model.document_id,
        position=model.position,
        text=model.text,
        headings=tuple(model.headings),
    )
