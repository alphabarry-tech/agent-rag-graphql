from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from app.domain.address import Address
from app.domain.exceptions import (
    CurrencyMismatchError,
    InvalidAddressError,
    InvalidOrderError,
    InvalidOrderTransitionError,
    OrderCannotBeCancelledError,
    ReturnNotAllowedError,
)
from app.domain.money import Money
from app.domain.order import Order, OrderLine, OrderStatus

NOW = datetime(2026, 11, 30, 10, 0, tzinfo=UTC)
PARIS = Address(street="12 rue de la Paix", postal_code="75002", city="Paris", country="FR")
JEAN_ID = uuid4()
SWIMSUIT_ID = uuid4()


def line(product_id=JEAN_ID, name="Jean slim", cents=39_90, quantity=2, returnable=True):
    return OrderLine(
        product_id=product_id,
        product_name=name,
        unit_price=Money(cents, "EUR"),
        quantity=quantity,
        is_returnable=returnable,
    )


def place(*lines: OrderLine, address: Address = PARIS) -> Order:
    return Order.place(
        customer_id=uuid4(),
        shipping_address=address,
        lines=list(lines) or [line()],
        now=NOW,
    )


def delivered_order(*lines: OrderLine) -> Order:
    order = place(*lines)
    order.ship(NOW + timedelta(days=1))
    order.deliver(NOW + timedelta(days=3))
    return order


# --- Création ----------------------------------------------------------------


def test_placed_order_has_total_and_status() -> None:
    order = place(line(), line(SWIMSUIT_ID, "Maillot", 25_00, 1, returnable=False))

    assert order.status is OrderStatus.PLACED
    assert order.total == Money(104_80, "EUR")


def test_order_needs_at_least_one_line() -> None:
    with pytest.raises(InvalidOrderError):
        Order.place(customer_id=uuid4(), shipping_address=PARIS, lines=[], now=NOW)


def test_line_quantity_must_be_positive() -> None:
    with pytest.raises(InvalidOrderError):
        line(quantity=0)


def test_same_product_cannot_appear_twice() -> None:
    with pytest.raises(InvalidOrderError):
        place(line(), line())


def test_mixed_currencies_are_refused() -> None:
    dollars = OrderLine(SWIMSUIT_ID, "Maillot", Money(25_00, "USD"), 1, False)
    with pytest.raises(CurrencyMismatchError):
        place(line(), dollars)


def test_country_not_delivered_is_refused() -> None:
    martinique = Address("1 rue Victor Hugo", "97200", "Fort-de-France", "MQ")
    with pytest.raises(InvalidOrderError):
        place(line(), address=martinique)


def test_address_keeps_leading_zero_and_requires_fields() -> None:
    assert Address("1 rue A", "01000", "Bourg", "FR").postal_code == "01000"
    with pytest.raises(InvalidAddressError):
        Address("", "75002", "Paris", "FR")


@pytest.mark.parametrize(
    ("cents", "eligible"),
    [(99_99, False), (100_00, True), (1_500_00, True), (1_500_01, False)],
)
def test_installments_between_100_and_1500_euros(cents: int, eligible: bool) -> None:
    order = place(line(cents=cents, quantity=1))
    assert order.is_eligible_for_installments is eligible


# --- Annulation --------------------------------------------------------------


def test_cancel_within_one_hour() -> None:
    order = place()
    order.cancel(NOW + timedelta(minutes=59))
    assert order.status is OrderStatus.CANCELLED


def test_cancel_after_one_hour_is_refused() -> None:
    order = place()
    with pytest.raises(OrderCannotBeCancelledError):
        order.cancel(NOW + timedelta(minutes=61))


def test_shipped_order_cannot_be_cancelled() -> None:
    order = place()
    order.ship(NOW + timedelta(minutes=10))
    with pytest.raises(OrderCannotBeCancelledError):
        order.cancel(NOW + timedelta(minutes=20))


# --- Expédition et livraison -------------------------------------------------


def test_ship_then_deliver() -> None:
    order = delivered_order()
    assert order.status is OrderStatus.DELIVERED
    assert order.shipped_at == NOW + timedelta(days=1)
    assert order.delivered_at == NOW + timedelta(days=3)


def test_cannot_deliver_before_shipping() -> None:
    with pytest.raises(InvalidOrderTransitionError):
        place().deliver(NOW)


def test_cancelled_order_cannot_be_shipped() -> None:
    order = place()
    order.cancel(NOW)
    with pytest.raises(InvalidOrderTransitionError):
        order.ship(NOW)


# --- Retours -----------------------------------------------------------------


def test_return_within_30_days() -> None:
    order = delivered_order()
    request = order.request_return(JEAN_ID, 1, NOW + timedelta(days=10))

    assert request.quantity == 1
    assert order.returnable_quantity(JEAN_ID) == 1


def test_return_before_delivery_is_refused() -> None:
    with pytest.raises(ReturnNotAllowedError):
        place().request_return(JEAN_ID, 1, NOW)


def test_return_after_30_days_is_refused() -> None:
    order = delivered_order()
    with pytest.raises(ReturnNotAllowedError):
        order.request_return(JEAN_ID, 1, NOW + timedelta(days=3, minutes=1) + timedelta(days=30))


def test_non_returnable_product_is_refused() -> None:
    order = delivered_order(line(), line(SWIMSUIT_ID, "Maillot", 25_00, 1, returnable=False))
    with pytest.raises(ReturnNotAllowedError):
        order.request_return(SWIMSUIT_ID, 1, NOW + timedelta(days=5))


def test_cannot_return_more_than_ordered() -> None:
    order = delivered_order()
    order.request_return(JEAN_ID, 2, NOW + timedelta(days=5))
    with pytest.raises(ReturnNotAllowedError):
        order.request_return(JEAN_ID, 1, NOW + timedelta(days=6))
