from app.application.ports.embedder import Embedder
from app.application.ports.text_chunker import TextChunker
from app.application.ports.vector_store import VectorStore
from app.domain.document_chunk import DocumentChunk, EmbeddedChunk
from app.domain.knowledge_document import KnowledgeDocument


class DocumentIndexingService:
    def __init__(
        self,
        chunker: TextChunker,
        embedder: Embedder,
        vector_store: VectorStore,
    ) -> None:
        self._chunker = chunker
        self._embedder = embedder
        self._vector_store = vector_store

    async def index_document(self, document: KnowledgeDocument) -> None:
        text_chunks = self._chunker.split(document.content)

        chunks = [
            DocumentChunk(
                document_id=document.id,
                position=position,
                text=text_chunk.text,
                headings=text_chunk.headings,
            )
            for position, text_chunk in enumerate(text_chunks)
        ]

        texts = [self._text_to_embed(chunk) for chunk in chunks]
        vectors = await self._embedder.embed_documents(texts)

        embedded_chunks = [
            EmbeddedChunk(chunk=chunk, vector=vector)
            for chunk, vector in zip(chunks, vectors, strict=True)
        ]

        await self._vector_store.replace_document_chunks(document.id, embedded_chunks)

    async def remove_document(self, document: KnowledgeDocument) -> None:
        await self._vector_store.delete_document_chunks(document.id)

    @staticmethod
    def _text_to_embed(chunk: DocumentChunk) -> str:
        if not chunk.headings:
            return chunk.text
        return " > ".join(chunk.headings) + "\n" + chunk.text
