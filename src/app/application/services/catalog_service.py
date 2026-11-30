"""Cas d'usage du catalogue : gérer les produits et les rechercher."""

from uuid import UUID

from app.application.ports.product_repository import ProductRepository
from app.application.ports.unit_of_work import UnitOfWork
from app.domain.catalog import LEGAL_WARRANTY_YEARS, Product
from app.domain.exceptions import ProductAlreadyExistsError, ProductNotFoundError
from app.domain.money import Money


class CatalogService:
    def __init__(self, products: ProductRepository, uow: UnitOfWork) -> None:
        self._products = products
        self._uow = uow

    async def create_product(
        self,
        *,
        sku: str,
        name: str,
        price: Money,
        stock: int = 0,
        is_returnable: bool = True,
        warranty_years: int = LEGAL_WARRANTY_YEARS,
        description: str = "",
    ) -> Product:
        # L'entité d'abord : elle valide et normalise la référence ("jean-42 " -> "JEAN-42").
        product = Product(
            sku=sku,
            name=name,
            price=price,
            stock=stock,
            is_returnable=is_returnable,
            warranty_years=warranty_years,
            description=description,
        )
        if await self._products.get_by_sku(product.sku) is not None:
            raise ProductAlreadyExistsError(product.sku)

        await self._products.save(product)
        await self._uow.commit()
        return product

    async def change_price(self, product_id: UUID, new_price: Money) -> Product:
        product = await self.get_product(product_id)
        product.change_price(new_price)  # la règle "prix positif" est dans l'entité
        await self._products.save(product)
        await self._uow.commit()
        return product

    async def restock(self, product_id: UUID, quantity: int) -> Product:
        product = await self.get_product(product_id)
        product.add_stock(quantity)
        await self._products.save(product)
        await self._uow.commit()
        return product

    async def get_product(self, product_id: UUID) -> Product:
        product = await self._products.get(product_id)
        if product is None:
            raise ProductNotFoundError(product_id)
        return product

    async def get_product_by_sku(self, sku: str) -> Product:
        product = await self._products.get_by_sku(sku.strip().upper())
        if product is None:
            raise ProductNotFoundError(sku)
        return product

    async def search_products(
        self,
        *,
        text: str | None = None,
        available_only: bool = False,
        limit: int = 20,
        offset: int = 0,
    ) -> list[Product]:
        return await self._products.search(
            text=text, available_only=available_only, limit=limit, offset=offset
        )
