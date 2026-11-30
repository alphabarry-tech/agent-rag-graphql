from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from app.application.services.catalog_service import CatalogService
from app.application.services.customer_service import CustomerService
from app.application.services.order_service import OrderItem, OrderService
from app.domain.address import Address
from app.domain.exceptions import (
    CustomerAlreadyExistsError,
    InsufficientStockError,
    OrderCannotBeCancelledError,
    OrderNotFoundError,
    ProductAlreadyExistsError,
    ProductNotFoundError,
)
from app.domain.money import Money
from app.domain.order import OrderStatus
from tests.fakes import (
    CountingUnitOfWork,
    FixedClock,
    InMemoryCustomerRepository,
    InMemoryOrderRepository,
    InMemoryProductRepository,
)

PARIS = Address("12 rue de la Paix", "75002", "Paris", "FR")


class Shop:
    """Les trois services branchés sur les mêmes faux adaptateurs."""

    def __init__(self) -> None:
        self.products = InMemoryProductRepository()
        self.customers = InMemoryCustomerRepository()
        self.orders = InMemoryOrderRepository()
        self.uow = CountingUnitOfWork()
        self.clock = FixedClock(datetime(2026, 11, 30, 10, 0, tzinfo=UTC))
        self.catalog = CatalogService(self.products, self.uow)
        self.customer_service = CustomerService(self.customers, self.uow)
        self.order_service = OrderService(
            self.orders, self.products, self.customers, self.uow, self.clock
        )


@pytest.fixture
async def shop() -> Shop:
    return Shop()


async def setup_order(shop: Shop, quantity: int = 2):
    customer = await shop.customer_service.register(
        name="Awa", email="awa@example.com", address=PARIS
    )
    jean = await shop.catalog.create_product(
        sku="jean-42", name="Jean slim", price=Money(39_90, "EUR"), stock=5
    )
    order = await shop.order_service.place_order(customer.id, [OrderItem(jean.id, quantity)])
    return customer, jean, order


# --- Catalogue et clients ------------------------------------------------------


async def test_sku_must_be_unique(shop: Shop) -> None:
    await shop.catalog.create_product(sku="jean-42", name="Jean", price=Money(39_90, "EUR"))
    with pytest.raises(ProductAlreadyExistsError):
        await shop.catalog.create_product(sku=" JEAN-42", name="Autre", price=Money(10_00, "EUR"))


async def test_email_must_be_unique(shop: Shop) -> None:
    await shop.customer_service.register(name="Awa", email="awa@example.com")
    with pytest.raises(CustomerAlreadyExistsError):
        await shop.customer_service.register(name="Awa 2", email="AWA@example.com")


# --- Passer une commande -------------------------------------------------------


async def test_place_order_removes_stock_and_copies_price(shop: Shop) -> None:
    _, jean, order = await setup_order(shop, quantity=2)

    assert order.total == Money(79_80, "EUR")
    assert (await shop.catalog.get_product(jean.id)).stock == 3

    await shop.catalog.change_price(jean.id, Money(49_90, "EUR"))
    saved = await shop.orders.get(order.id)
    assert saved is not None
    assert saved.lines[0].unit_price == Money(39_90, "EUR")  # le prix de l'achat est figé


async def test_insufficient_stock_saves_nothing(shop: Shop) -> None:
    customer = await shop.customer_service.register(
        name="Awa", email="awa@example.com", address=PARIS
    )
    jean = await shop.catalog.create_product(
        sku="j", name="Jean", price=Money(39_90, "EUR"), stock=1
    )
    commits_before = shop.uow.commits

    with pytest.raises(InsufficientStockError):
        await shop.order_service.place_order(customer.id, [OrderItem(jean.id, 2)])

    assert shop.uow.commits == commits_before
    assert (await shop.catalog.get_product(jean.id)).stock == 1
    assert shop.orders.items == {}


async def test_unknown_product_is_refused(shop: Shop) -> None:
    customer = await shop.customer_service.register(
        name="Awa", email="awa@example.com", address=PARIS
    )
    with pytest.raises(ProductNotFoundError):
        await shop.order_service.place_order(customer.id, [OrderItem(uuid4(), 1)])


# --- Annuler -------------------------------------------------------------------


async def test_cancel_puts_items_back_in_stock(shop: Shop) -> None:
    customer, jean, order = await setup_order(shop, quantity=2)
    shop.clock.advance(timedelta(minutes=30))

    cancelled = await shop.order_service.cancel_order(customer.id, order.id)

    assert cancelled.status is OrderStatus.CANCELLED
    assert (await shop.catalog.get_product(jean.id)).stock == 5


async def test_cancel_after_one_hour_is_refused(shop: Shop) -> None:
    customer, _, order = await setup_order(shop)
    shop.clock.advance(timedelta(minutes=61))

    with pytest.raises(OrderCannotBeCancelledError):
        await shop.order_service.cancel_order(customer.id, order.id)


# --- Sécurité : chacun ses commandes ---------------------------------------------


async def test_customer_cannot_see_another_customer_order(shop: Shop) -> None:
    _, _, order = await setup_order(shop)
    intruder = await shop.customer_service.register(name="Bob", email="bob@example.com")

    with pytest.raises(OrderNotFoundError):
        await shop.order_service.get_my_order(intruder.id, order.id)
    with pytest.raises(OrderNotFoundError):
        await shop.order_service.cancel_order(intruder.id, order.id)
    assert await shop.order_service.list_my_orders(intruder.id) == []


# --- Livraison et retour ---------------------------------------------------------


async def test_ship_deliver_then_return(shop: Shop) -> None:
    customer, jean, order = await setup_order(shop, quantity=2)
    shop.clock.advance(timedelta(days=1))
    await shop.order_service.ship_order(order.id)
    shop.clock.advance(timedelta(days=2))
    await shop.order_service.deliver_order(order.id)
    shop.clock.advance(timedelta(days=10))

    request = await shop.order_service.request_return(customer.id, order.id, jean.id, 1)

    assert request.quantity == 1
    saved = await shop.order_service.get_my_order(customer.id, order.id)
    assert saved.returnable_quantity(jean.id) == 1
