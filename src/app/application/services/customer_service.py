"""Cas d'usage des clients : inscription et mise à jour du profil."""

from uuid import UUID

from app.application.ports.customer_repository import CustomerRepository
from app.application.ports.unit_of_work import UnitOfWork
from app.domain.address import Address
from app.domain.customer import Customer
from app.domain.exceptions import CustomerAlreadyExistsError, CustomerNotFoundError


class CustomerService:
    def __init__(self, customers: CustomerRepository, uow: UnitOfWork) -> None:
        self._customers = customers
        self._uow = uow

    async def register(self, *, name: str, email: str, address: Address | None = None) -> Customer:
        customer = Customer(name=name, email=email, address=address)  # normalise l'e-mail
        await self._ensure_email_is_free(customer.email)

        await self._customers.save(customer)
        await self._uow.commit()
        return customer

    async def get_customer(self, customer_id: UUID) -> Customer:
        customer = await self._customers.get(customer_id)
        if customer is None:
            raise CustomerNotFoundError(customer_id)
        return customer

    async def change_address(self, customer_id: UUID, new_address: Address) -> Customer:
        customer = await self.get_customer(customer_id)
        customer.move_to(new_address)
        await self._customers.save(customer)
        await self._uow.commit()
        return customer

    async def change_email(self, customer_id: UUID, new_email: str) -> Customer:
        customer = await self.get_customer(customer_id)
        customer.change_email(new_email)  # valide et normalise
        existing = await self._customers.get_by_email(customer.email)
        if existing is not None and existing.id != customer.id:
            raise CustomerAlreadyExistsError(customer.email)

        await self._customers.save(customer)
        await self._uow.commit()
        return customer

    async def _ensure_email_is_free(self, email: str) -> None:
        if await self._customers.get_by_email(email) is not None:
            raise CustomerAlreadyExistsError(email)
