from collections.abc import AsyncIterator
from functools import lru_cache
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapter.langchain.text_chunker import LangChainTextChunker
from app.adapter.litellm.chat_model import LiteLLMChatModel
from app.adapter.postgres.customer_repository import PostgresCustomerRepository
from app.adapter.postgres.document_repository import PostgresDocumentRepository
from app.adapter.postgres.order_repository import PostgresOrderRepository
from app.adapter.postgres.product_repository import PostgresProductRepository
from app.adapter.postgres.unit_of_work import SqlAlchemyUnitOfWork
from app.adapter.postgres.vector_store import PgVectorStore
from app.adapter.system.clock import SystemClock
from app.adapter.voyage.embedder import VoyageEmbedder
from app.application.ports.chat_model import ChatModel
from app.application.ports.clock import Clock
from app.application.ports.embedder import Embedder
from app.application.ports.text_chunker import TextChunker
from app.application.ports.vector_store import VectorStore
from app.application.services.catalog_service import CatalogService
from app.application.services.customer_service import CustomerService
from app.application.services.document_index_service import DocumentIndexingService
from app.application.services.knowledge_base_service import KnowledgeBaseService
from app.application.services.order_service import OrderService
from app.application.services.support_chat_service import SupportChatService
from app.config import Settings


@lru_cache
def get_settings() -> Settings:
    return Settings()


async def get_session(request: Request) -> AsyncIterator[AsyncSession]:
    async with request.app.state.session_factory() as session:
        yield session


SessionDep = Annotated[AsyncSession, Depends(get_session)]


@lru_cache
def get_text_chunker() -> TextChunker:
    return LangChainTextChunker()


@lru_cache
def get_embedder() -> Embedder:
    settings = get_settings()
    return VoyageEmbedder(
        api_key=settings.voyage_api_key.get_secret_value(),
        model=settings.embedding_model,
    )


def get_vector_store(session: SessionDep) -> VectorStore:
    return PgVectorStore(session)


@lru_cache
def get_chat_model() -> ChatModel:
    settings = get_settings()
    return LiteLLMChatModel(
        model=settings.chat_model,
        api_key=settings.groq_api_key.get_secret_value(),
    )


def get_document_indexing_service(
    chunker: Annotated[TextChunker, Depends(get_text_chunker)],
    embedder: Annotated[Embedder, Depends(get_embedder)],
    vector_store: Annotated[VectorStore, Depends(get_vector_store)],
) -> DocumentIndexingService:
    return DocumentIndexingService(chunker, embedder, vector_store)


def get_service_support_chat(
    embedder: Annotated[Embedder, Depends(get_embedder)],
    store: Annotated[VectorStore, Depends(get_vector_store)],
    chat_model: Annotated[ChatModel, Depends(get_chat_model)],
) -> SupportChatService:
    return SupportChatService(chat_model, embedder, store)


def get_service(
    session: SessionDep,
    indexer: Annotated[DocumentIndexingService, Depends(get_document_indexing_service)],
) -> KnowledgeBaseService:
    return KnowledgeBaseService(
        PostgresDocumentRepository(session), SqlAlchemyUnitOfWork(session), indexer
    )


ServiceDep = Annotated[KnowledgeBaseService, Depends(get_service)]
DocumentIndexingServiceDep = Annotated[
    DocumentIndexingService, Depends(get_document_indexing_service)
]

SupportChatServiceDep = Annotated[SupportChatService, Depends(get_service_support_chat)]


# --- Boutique -------------------------------------------------------------------
# Chaque service reçoit des repositories et un Unit of Work construits sur LA MÊME
# session : tout ce qu'un cas d'usage écrit est validé par un seul commit.


@lru_cache
def get_clock() -> Clock:
    return SystemClock()


def get_catalog_service(session: SessionDep) -> CatalogService:
    return CatalogService(PostgresProductRepository(session), SqlAlchemyUnitOfWork(session))


def get_customer_service(session: SessionDep) -> CustomerService:
    return CustomerService(PostgresCustomerRepository(session), SqlAlchemyUnitOfWork(session))


def get_order_service(
    session: SessionDep, clock: Annotated[Clock, Depends(get_clock)]
) -> OrderService:
    return OrderService(
        orders=PostgresOrderRepository(session),
        products=PostgresProductRepository(session),
        customers=PostgresCustomerRepository(session),
        uow=SqlAlchemyUnitOfWork(session),
        clock=clock,
    )


CatalogServiceDep = Annotated[CatalogService, Depends(get_catalog_service)]
CustomerServiceDep = Annotated[CustomerService, Depends(get_customer_service)]
OrderServiceDep = Annotated[OrderService, Depends(get_order_service)]
