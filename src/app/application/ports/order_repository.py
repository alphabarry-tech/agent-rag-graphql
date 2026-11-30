from typing import Protocol
from uuid import UUID

from app.application.ports.repository import Repository
from app.domain.order import Order


class OrderRepository(Repository[Order, UUID], Protocol):
    """Hérite de get() et save() : on charge et enregistre toujours la commande ENTIÈRE,
    avec ses lignes et ses retours. Il n'y a donc pas de OrderLineRepository."""

    async def list_for_customer(
        self, customer_id: UUID, *, limit: int = 20, offset: int = 0
    ) -> list[Order]: ...
