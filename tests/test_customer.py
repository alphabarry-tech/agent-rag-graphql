import pytest

from app.domain.address import Address
from app.domain.customer import Customer
from app.domain.exceptions import InvalidCustomerError

PARIS = Address("12 rue de la Paix", "75002", "Paris", "FR")
LYON = Address("5 place Bellecour", "69002", "Lyon", "FR")


def test_customer_email_is_normalized() -> None:
    customer = Customer(name=" Awa Diallo ", email=" Awa.Diallo@Example.com ")

    assert customer.name == "Awa Diallo"
    assert customer.email == "awa.diallo@example.com"
    assert customer.address is None


@pytest.mark.parametrize(
    "email", ["", "awa", "awa@", "@example.com", "awa@example", "a wa@example.com"]
)
def test_invalid_email_is_refused(email: str) -> None:
    with pytest.raises(InvalidCustomerError):
        Customer(name="Awa", email=email)


def test_name_is_required() -> None:
    with pytest.raises(InvalidCustomerError):
        Customer(name="  ", email="awa@example.com")


def test_moving_replaces_the_address() -> None:
    customer = Customer(name="Awa", email="awa@example.com", address=PARIS)
    customer.move_to(LYON)
    assert customer.address == LYON


def test_change_email_is_validated() -> None:
    customer = Customer(name="Awa", email="awa@example.com")
    with pytest.raises(InvalidCustomerError):
        customer.change_email("pas-un-email")
    assert customer.email == "awa@example.com"
