"""Adaptateurs de test : ils respectent les ports, sans base de données ni horloge réelle."""

from copy import deepcopy
from datetime import datetime, timedelta
from uuid import UUID

from app.domain.catalog import Product
from app.domain.customer import Customer
from app.domain.order import Order


class FixedClock:
    def __init__(self, now: datetime) -> None:
        self._now = now

    def now(self) -> datetime:
        return self._now

    def advance(self, delta: timedelta) -> None:
        self._now += delta


class CountingUnitOfWork:
    def __init__(self) -> None:
        self.commits = 0

    async def commit(self) -> None:
        self.commits += 1

    async def rollback(self) -> None:
        pass


class InMemoryStore[T]:
    """Stocke des COPIES, comme une vraie base : modifier un objet chargé
    ne change rien tant qu'il n'est pas sauvegardé."""

    def __init__(self) -> None:
        self.items: dict[UUID, T] = {}

    async def get(self, entity_id: UUID) -> T | None:
        item = self.items.get(entity_id)
        return deepcopy(item) if item is not None else None

    async def save(self, entity: T) -> None:
        self.items[entity.id] = deepcopy(entity)  # type: ignore[attr-defined]


class InMemoryProductRepository(InMemoryStore[Product]):
    async def get_by_sku(self, sku: str) -> Product | None:
        return next((deepcopy(p) for p in self.items.values() if p.sku == sku), None)

    async def get_many(self, product_ids: list[UUID], *, lock: bool = False) -> list[Product]:
        return [deepcopy(self.items[i]) for i in dict.fromkeys(product_ids) if i in self.items]

    async def search(
        self,
        *,
        text: str | None = None,
        available_only: bool = False,
        limit: int = 20,
        offset: int = 0,
    ) -> list[Product]:
        products = [
            p
            for p in self.items.values()
            if (text is None or text.lower() in p.name.lower())
            and (not available_only or p.is_available)
        ]
        return deepcopy(products[offset : offset + limit])


class InMemoryCustomerRepository(InMemoryStore[Customer]):
    async def get_by_email(self, email: str) -> Customer | None:
        return next((deepcopy(c) for c in self.items.values() if c.email == email), None)


class InMemoryOrderRepository(InMemoryStore[Order]):
    async def list_for_customer(
        self, customer_id: UUID, *, limit: int = 20, offset: int = 0
    ) -> list[Order]:
        orders = sorted(
            (o for o in self.items.values() if o.customer_id == customer_id),
            key=lambda o: o.placed_at,
            reverse=True,
        )
        return deepcopy(orders[offset : offset + limit])
