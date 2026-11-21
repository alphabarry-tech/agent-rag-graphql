from voyageai.client_async import AsyncClient

from app.application.ports.embedder import Embedder


class VoyageEmbedder(Embedder):
    def __init__(self, api_key: str, model: str = "voyage-4") -> None:
        self._client = AsyncClient(api_key=api_key)
        self._model = model

    async def embed_documents(self, texts: list[str]) -> list[tuple[float, ...]]:
        if not texts:
            return []

        result = await self._client.embed(texts, model=self._model, input_type="document")
        return [tuple(vector) for vector in result.embeddings]

    async def embed_query(self, text: str) -> tuple[float, ...]:
        result = await self._client.embed([text], model=self._model, input_type="query")
        return tuple(result.embeddings[0])
