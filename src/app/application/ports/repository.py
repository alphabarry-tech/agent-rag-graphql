from typing import Protocol


class Repository[T, ID](Protocol):
    """Opérations communes à toutes les entités : récupérer et sauvegarder."""

    async def get(self, entity_id: ID) -> T | None: ...

    async def save(self, entity: T) -> None: ...
