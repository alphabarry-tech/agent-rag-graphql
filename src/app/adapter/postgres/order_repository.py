from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapter.postgres.models import OrderModel
from app.adapter.postgres.shop_mappers import to_order, to_order_model
from app.application.ports.order_repository import OrderRepository
from app.domain.order import Order


class PostgresOrderRepository(OrderRepository):
    """Une commande = une ligne dans orders + ses order_lines + ses order_returns.
    Grâce aux relations de OrderModel, tout se charge et s'enregistre ensemble."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self, entity_id: UUID) -> Order | None:
        model = await self._session.get(OrderModel, entity_id)
        return to_order(model) if model is not None else None

    async def list_for_customer(
        self, customer_id: UUID, *, limit: int = 20, offset: int = 0
    ) -> list[Order]:
        stmt = (
            select(OrderModel)
            .where(OrderModel.customer_id == customer_id)
            .order_by(OrderModel.placed_at.desc(), OrderModel.id)
            .offset(offset)
            .limit(limit)
        )
        return [to_order(model) for model in await self._session.scalars(stmt)]

    async def save(self, entity: Order) -> None:
        # merge compare avec ce qui est en base : met à jour la commande, ajoute les
        # nouveaux retours, et (delete-orphan) supprime ce qui n'existe plus.
        await self._session.merge(to_order_model(entity))
        await self._session.flush()
