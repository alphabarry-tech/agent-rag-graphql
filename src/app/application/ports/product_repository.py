from typing import Protocol
from uuid import UUID

from app.application.ports.repository import Repository
from app.domain.catalog import Product


class ProductRepository(Repository[Product, UUID], Protocol):
    """Hérite de get() et save(). Ajoute ce que demandent le catalogue et les commandes."""

    async def get_by_sku(self, sku: str) -> Product | None: ...

    async def get_many(self, product_ids: list[UUID], *, lock: bool = False) -> list[Product]:
        """lock=True : réserve ces produits jusqu'au commit, pour qu'une autre commande
        ne puisse pas lire le même stock en même temps."""
        ...

    async def search(
        self,
        *,
        text: str | None = None,
        available_only: bool = False,
        limit: int = 20,
        offset: int = 0,
    ) -> list[Product]: ...
