"""Cas d'usage des commandes.

Toutes les méthodes "client" reçoivent customer_id : une commande d'un autre client
répond OrderNotFoundError, sans révéler qu'elle existe. L'agent héritera de cette protection.
"""

from dataclasses import dataclass
from uuid import UUID

from app.application.ports.clock import Clock
from app.application.ports.customer_repository import CustomerRepository
from app.application.ports.order_repository import OrderRepository
from app.application.ports.product_repository import ProductRepository
from app.application.ports.unit_of_work import UnitOfWork
from app.domain.address import Address
from app.domain.exceptions import (
    CustomerNotFoundError,
    InvalidOrderError,
    OrderNotFoundError,
    ProductNotFoundError,
)
from app.domain.order import Order, OrderLine, ReturnRequest


@dataclass(frozen=True)
class OrderItem:
    """Ce que le client demande : un produit et une quantité. Le prix, lui, vient du catalogue."""

    product_id: UUID
    quantity: int


class OrderService:
    def __init__(
        self,
        orders: OrderRepository,
        products: ProductRepository,
        customers: CustomerRepository,
        uow: UnitOfWork,
        clock: Clock,
    ) -> None:
        self._orders = orders
        self._products = products
        self._customers = customers
        self._uow = uow
        self._clock = clock

    # --- Client et agent ------------------------------------------------------

    async def place_order(
        self,
        customer_id: UUID,
        items: list[OrderItem],
        shipping_address: Address | None = None,
    ) -> Order:

        customer = await self._customers.get(customer_id)
        if customer is None:
            raise CustomerNotFoundError(customer_id)
        address = shipping_address or customer.address
        if address is None:
            raise InvalidOrderError("Une adresse de livraison est nécessaire")

        product_ids = [item.product_id for item in items]
        products = {p.id: p for p in await self._products.get_many(product_ids, lock=True)}
        for item in items:
            if item.product_id not in products:
                raise ProductNotFoundError(item.product_id)

        lines = [
            OrderLine(
                product_id=item.product_id,
                product_name=products[item.product_id].name,
                unit_price=products[item.product_id].price,
                quantity=item.quantity,
                is_returnable=products[item.product_id].is_returnable,
            )
            for item in items
        ]
        order = Order.place(
            customer_id=customer_id,
            shipping_address=address,
            lines=lines,
            now=self._clock.now(),
        )

        for item in items:
            products[item.product_id].remove_stock(item.quantity)

        for product in products.values():
            await self._products.save(product)
        await self._orders.save(order)
        await self._uow.commit()
        return order

    async def cancel_order(self, customer_id: UUID, order_id: UUID) -> Order:
        order = await self.get_my_order(customer_id, order_id)
        order.cancel(self._clock.now())

        # Les articles réservés retournent en stock.
        products = {p.id: p for p in await self._products.get_many(_product_ids(order), lock=True)}
        for line in order.lines:
            product = products.get(line.product_id)
            if product is not None:  # un produit retiré du catalogue est simplement ignoré
                product.add_stock(line.quantity)
                await self._products.save(product)

        await self._orders.save(order)
        await self._uow.commit()
        return order

    async def request_return(
        self, customer_id: UUID, order_id: UUID, product_id: UUID, quantity: int
    ) -> ReturnRequest:
        order = await self.get_my_order(customer_id, order_id)
        request = order.request_return(product_id, quantity, self._clock.now())
        await self._orders.save(order)
        await self._uow.commit()
        return request

    async def get_my_order(self, customer_id: UUID, order_id: UUID) -> Order:
        order = await self._orders.get(order_id)
        if order is None or order.customer_id != customer_id:
            raise OrderNotFoundError(order_id)  # même erreur : on ne révèle rien
        return order

    async def list_my_orders(
        self, customer_id: UUID, *, limit: int = 20, offset: int = 0
    ) -> list[Order]:
        return await self._orders.list_for_customer(customer_id, limit=limit, offset=offset)

    async def ship_order(self, order_id: UUID) -> Order:
        order = await self._get_order(order_id)
        order.ship(self._clock.now())
        await self._orders.save(order)
        await self._uow.commit()
        return order

    async def deliver_order(self, order_id: UUID) -> Order:
        order = await self._get_order(order_id)
        order.deliver(self._clock.now())
        await self._orders.save(order)
        await self._uow.commit()
        return order

    async def _get_order(self, order_id: UUID) -> Order:
        order = await self._orders.get(order_id)
        if order is None:
            raise OrderNotFoundError(order_id)
        return order


def _product_ids(order: Order) -> list[UUID]:
    return [line.product_id for line in order.lines]
