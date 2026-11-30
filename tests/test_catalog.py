import pytest

from app.domain.catalog import Product
from app.domain.exceptions import InsufficientStockError, InvalidProductError
from app.domain.money import Money


def jean(**changes) -> Product:
    values = {"sku": "jean-slim-42 ", "name": "Jean slim", "price": Money(39_90, "EUR"), "stock": 5}
    return Product(**(values | changes))


def test_new_product_is_normalized_and_returnable_by_default() -> None:
    product = jean()

    assert product.sku == "JEAN-SLIM-42"
    assert product.is_returnable is True
    assert product.warranty_years == 2


@pytest.mark.parametrize(
    "changes",
    [{"name": "  "}, {"sku": ""}, {"price": Money(0, "EUR")}, {"stock": -1}, {"warranty_years": 1}],
)
def test_invalid_product_is_refused(changes: dict) -> None:
    with pytest.raises(InvalidProductError):
        jean(**changes)


def test_product_without_stock_is_not_available() -> None:
    assert jean(stock=1).is_available is True
    assert jean(stock=0).is_available is False


def test_remove_stock() -> None:
    product = jean(stock=5)
    product.remove_stock(2)
    assert product.stock == 3


def test_remove_more_than_available_is_refused() -> None:
    product = jean(stock=1)
    with pytest.raises(InsufficientStockError):
        product.remove_stock(2)
    assert product.stock == 1


def test_quantity_must_be_positive() -> None:
    with pytest.raises(InvalidProductError):
        jean().add_stock(0)


def test_change_price() -> None:
    product = jean()
    product.change_price(Money(29_90, "EUR"))
    assert product.price == Money(29_90, "EUR")
