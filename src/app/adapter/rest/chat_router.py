from fastapi import APIRouter

from app.adapter.rest.schemas import ChatRequest, ChatResponse, SourceResponse
from app.dependencies import SupportChatServiceDep
from app.domain.chat import ChatMessage

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
async def chat(body: ChatRequest, service: SupportChatServiceDep) -> ChatResponse:
<<<<<<< HEAD
    history = [
        ChatMessage(role=message.role, content=message.content) for message in body.history
    ]
=======
    history = [ChatMessage(role=message.role, content=message.content) for message in body.history]
>>>>>>> 02dbd83 (Base de connaissance, RAG, boutique et migration Alembic)
    answer = await service.answer(body.question, history)

    return ChatResponse(
        answer=answer.text,
        sources=[
            SourceResponse(
                document_id=source.chunk.document_id,
                headings=list(source.chunk.headings),
                text=source.chunk.text,
            )
            for source in answer.sources
        ],
    )
