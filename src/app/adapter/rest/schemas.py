from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict,Field

from app.domain.knowledge_document import DocumentCategory, DocumentStatus
from app.domain.chat import ChatRole
from app.domain.document_chunk import RetrievedChunk

class DocumentCreateRequest(BaseModel):
    title: str
    category: DocumentCategory
    content: str


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    title: str
    category: DocumentCategory
    content: str
    status: DocumentStatus
    is_searchable: bool
    created_at: datetime
    updated_at: datetime


class DocumentContentUpdateRequest(BaseModel):
    content: str

class ChatMessageSchema(BaseModel):
    role: ChatRole
    content: str = Field(min_length=1, max_length=2000)


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=1000)
    history: list[ChatMessageSchema] = Field(default_factory=list, max_length=20)


class SourceResponse(BaseModel):
    document_id: UUID
    headings: list[str]
    text: str


class ChatResponse(BaseModel):
    answer: str
    sources: list[SourceResponse]