from typing import Protocol
from uuid import UUID

from app.application.ports.repository import Repository
from app.domain.customer import Customer


class CustomerRepository(Repository[Customer, UUID], Protocol):
    """Hérite de get() et save(). Ajoute ce que demandent les cas d'usage des clients."""

    async def get_by_email(self, email: str) -> Customer | None: ...
