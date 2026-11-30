from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapter.postgres.integrity import violated_constraint
from app.adapter.postgres.models import CustomerModel
from app.adapter.postgres.shop_mappers import to_customer, to_customer_model
from app.application.ports.customer_repository import CustomerRepository
from app.domain.customer import Customer
from app.domain.exceptions import CustomerAlreadyExistsError


class PostgresCustomerRepository(CustomerRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self, entity_id: UUID) -> Customer | None:
        model = await self._session.get(CustomerModel, entity_id)
        return to_customer(model) if model is not None else None

    async def get_by_email(self, email: str) -> Customer | None:
        model = await self._session.scalar(
            select(CustomerModel).where(CustomerModel.email == email)
        )
        return to_customer(model) if model is not None else None

    async def save(self, entity: Customer) -> None:
        await self._session.merge(to_customer_model(entity))
        try:
            await self._session.flush()  # envoie le SQL sans valider : l'unicité est vérifiée ici
        except IntegrityError as error:
            if violated_constraint(error) == "customers_email_key":
                raise CustomerAlreadyExistsError(entity.email) from error
            raise
