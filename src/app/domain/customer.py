"""Agrégat Client."""

from dataclasses import dataclass, field
from uuid import UUID, uuid4

from app.domain.address import Address
from app.domain.exceptions import InvalidCustomerError


def _normalize_email(email: str) -> str:
    email = email.strip().lower()
    local, _, domain = email.partition("@")
    if not local or "." not in domain or " " in email:
        raise InvalidCustomerError(f"Adresse e-mail invalide : {email!r}")
    return email


@dataclass
class Customer:
    name: str
    email: str
    address: Address | None = None  # facultative : chaque commande copie son adresse de livraison
    id: UUID = field(default_factory=uuid4)

    def __post_init__(self) -> None:
        self.name = self.name.strip()
        if not self.name:
            raise InvalidCustomerError("Le nom du client est obligatoire")
        self.email = _normalize_email(self.email)

    def change_email(self, new_email: str) -> None:
        self.email = _normalize_email(new_email)

    def move_to(self, new_address: Address) -> None:
        """On remplace l'adresse : les commandes passées gardent la leur."""
        self.address = new_address
