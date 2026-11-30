"""Agrégat Commande : Order est la racine, OrderLine et ReturnRequest n'existent qu'à l'intérieur.

L'heure actuelle (`now`) est toujours reçue en paramètre : les règles de délai
(annulation sous 1 heure, retour sous 30 jours) se testent ainsi sans attendre.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import StrEnum, auto
from uuid import UUID, uuid4

from app.domain.address import Address
from app.domain.exceptions import (
    InvalidOrderError,
    InvalidOrderTransitionError,
    OrderCannotBeCancelledError,
    ReturnNotAllowedError,
)
from app.domain.money import Money

CANCELLATION_DELAY = timedelta(hours=1)
RETURN_DELAY = timedelta(days=30)
SHIPPABLE_COUNTRIES = frozenset({"FR", "BE", "LU", "CH"})
INSTALLMENTS_MIN_AMOUNT = 100_00  # en centimes : 100 €
INSTALLMENTS_MAX_AMOUNT = 1_500_00  # 1 500 €


class OrderStatus(StrEnum):
    PLACED = auto()
    SHIPPED = auto()
    DELIVERED = auto()
    CANCELLED = auto()


@dataclass(frozen=True)
class OrderLine:
    """Objet valeur : copie du produit AU MOMENT de l'achat (nom, prix, retour possible)."""

    product_id: UUID
    product_name: str
    unit_price: Money
    quantity: int
    is_returnable: bool

    def __post_init__(self) -> None:
        if not self.product_name.strip():
            raise InvalidOrderError("Une ligne de commande doit avoir un nom de produit")
        if self.quantity < 1:
            raise InvalidOrderError("La quantité d'une ligne doit être au moins 1")

    @property
    def subtotal(self) -> Money:
        return self.unit_price * self.quantity


@dataclass(frozen=True)
class ReturnRequest:
    product_id: UUID
    quantity: int
    requested_at: datetime


@dataclass
class Order:
    customer_id: UUID
    shipping_address: Address
    lines: tuple[OrderLine, ...]
    placed_at: datetime
    id: UUID = field(default_factory=uuid4)
    status: OrderStatus = OrderStatus.PLACED
    shipped_at: datetime | None = None
    delivered_at: datetime | None = None
    returns: tuple[ReturnRequest, ...] = ()

    def __post_init__(self) -> None:
        if not self.lines:
            raise InvalidOrderError("Une commande doit contenir au moins une ligne")

        product_ids = [line.product_id for line in self.lines]
        if len(product_ids) != len(set(product_ids)):
            raise InvalidOrderError("Un même produit ne peut apparaître que sur une seule ligne")

        if self.shipping_address.country not in SHIPPABLE_COUNTRIES:
            raise InvalidOrderError(
                f"Nous ne livrons pas dans ce pays : {self.shipping_address.country}"
            )

        _ = self.total  # lève CurrencyMismatchError si les lignes mélangent les devises

    # --- Création --------------------------------------------------------

    @classmethod
    def place(
        cls,
        *,
        customer_id: UUID,
        shipping_address: Address,
        lines: list[OrderLine],
        now: datetime,
    ) -> Order:
        """Passer une nouvelle commande. Le constructeur sert aussi à recharger une commande."""
        return cls(
            customer_id=customer_id,
            shipping_address=shipping_address,
            lines=tuple(lines),
            placed_at=now,
        )

    @property
    def total(self) -> Money:
        total = self.lines[0].subtotal
        for line in self.lines[1:]:
            total = total + line.subtotal
        return total

    @property
    def is_eligible_for_installments(self) -> bool:
        """Paiement en trois fois : de 100 € à 1 500 €."""
        return INSTALLMENTS_MIN_AMOUNT <= self.total.montant <= INSTALLMENTS_MAX_AMOUNT

    def can_be_cancelled(self, now: datetime) -> bool:
        return self.status is OrderStatus.PLACED and now - self.placed_at <= CANCELLATION_DELAY

    def returnable_quantity(self, product_id: UUID) -> int:
        line = self._find_line(product_id)
        if line is None or not line.is_returnable:
            return 0
        already_returned = sum(r.quantity for r in self.returns if r.product_id == product_id)
        return line.quantity - already_returned

    def cancel(self, now: datetime) -> None:
        if self.status is not OrderStatus.PLACED:
            raise OrderCannotBeCancelledError("La commande est déjà expédiée ou annulée")
        if now - self.placed_at > CANCELLATION_DELAY:
            raise OrderCannotBeCancelledError(
                "Le délai d'annulation d'1 heure est dépassé : effectuez un retour après réception"
            )
        self.status = OrderStatus.CANCELLED

    def ship(self, now: datetime) -> None:
        self._ensure_status(OrderStatus.PLACED, "expédier")
        self.status = OrderStatus.SHIPPED
        self.shipped_at = now

    def deliver(self, now: datetime) -> None:
        self._ensure_status(OrderStatus.SHIPPED, "livrer")
        self.status = OrderStatus.DELIVERED
        self.delivered_at = now

    def request_return(self, product_id: UUID, quantity: int, now: datetime) -> ReturnRequest:
        if self.status is not OrderStatus.DELIVERED or self.delivered_at is None:
            raise ReturnNotAllowedError("Un retour n'est possible qu'après la livraison")
        if now - self.delivered_at > RETURN_DELAY:
            raise ReturnNotAllowedError("Le délai de retour de 30 jours est dépassé")

        line = self._find_line(product_id)
        if line is None:
            raise ReturnNotAllowedError("Ce produit ne fait pas partie de la commande")
        if not line.is_returnable:
            raise ReturnNotAllowedError(f"« {line.product_name} » ne peut pas être retourné")
        if quantity < 1:
            raise ReturnNotAllowedError("La quantité à retourner doit être au moins 1")
        if quantity > self.returnable_quantity(product_id):
            raise ReturnNotAllowedError(
                f"Vous pouvez retourner au plus {self.returnable_quantity(product_id)} "
                f"« {line.product_name} »"
            )

        request = ReturnRequest(product_id=product_id, quantity=quantity, requested_at=now)
        self.returns = (*self.returns, request)
        return request

    # --- Méthodes internes --------------------------------------------------

    def _find_line(self, product_id: UUID) -> OrderLine | None:
        return next((line for line in self.lines if line.product_id == product_id), None)

    def _ensure_status(self, expected: OrderStatus, action: str) -> None:
        if self.status is not expected:
            raise InvalidOrderTransitionError(
                f"Impossible de {action} une commande au statut « {self.status} »"
            )
