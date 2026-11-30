from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapter.postgres.integrity import violated_constraint
from app.adapter.postgres.models import ProductModel
from app.adapter.postgres.shop_mappers import to_product, to_product_model
from app.application.ports.product_repository import ProductRepository
from app.domain.catalog import Product
from app.domain.exceptions import ProductAlreadyExistsError


class PostgresProductRepository(ProductRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self, entity_id: UUID) -> Product | None:
        model = await self._session.get(ProductModel, entity_id)
        return to_product(model) if model is not None else None

    async def get_by_sku(self, sku: str) -> Product | None:
        model = await self._session.scalar(select(ProductModel).where(ProductModel.sku == sku))
        return to_product(model) if model is not None else None

    async def get_many(self, product_ids: list[UUID], *, lock: bool = False) -> list[Product]:
        if not product_ids:
            return []
        # Trier par id : deux commandes verrouillent dans le même ordre (pas d'interblocage).
        stmt = (
            select(ProductModel).where(ProductModel.id.in_(product_ids)).order_by(ProductModel.id)
        )
        if lock:
            stmt = stmt.with_for_update()  # SELECT ... FOR UPDATE : les autres attendent le commit
            stmt = stmt.execution_options(populate_existing=True)  # relit le stock à jour
        return [to_product(model) for model in await self._session.scalars(stmt)]

    async def search(
        self,
        *,
        text: str | None = None,
        available_only: bool = False,
        limit: int = 20,
        offset: int = 0,
    ) -> list[Product]:
        stmt = select(ProductModel)
        if text:
            stmt = stmt.where(
                ProductModel.name.icontains(text, autoescape=True)
                | ProductModel.sku.icontains(text, autoescape=True)
            )
        if available_only:
            stmt = stmt.where(ProductModel.stock > 0)
        stmt = stmt.order_by(ProductModel.name, ProductModel.id).offset(offset).limit(limit)
        return [to_product(model) for model in await self._session.scalars(stmt)]

    async def save(self, entity: Product) -> None:
        await self._session.merge(to_product_model(entity))
        try:
            await self._session.flush()
        except IntegrityError as error:
            if violated_constraint(error) == "products_sku_key":
                raise ProductAlreadyExistsError(entity.sku) from error
            # ck_products_stock_not_negative ne devrait jamais se déclencher grâce au verrou
            # de get_many(lock=True) : si c'est le cas, c'est un bug, on laisse l'erreur remonter.
            raise
