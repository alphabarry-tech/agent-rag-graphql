"""Agrégat Produit : un article du catalogue, avec son prix et son stock."""

from dataclasses import dataclass, field
from uuid import UUID, uuid4

from app.domain.exceptions import InsufficientStockError, InvalidProductError
from app.domain.money import Money

LEGAL_WARRANTY_YEARS = 2  # garantie légale de conformité : le minimum pour tout produit neuf


@dataclass
class Product:
    sku: str  # référence unique du produit, par exemple "JEAN-SLIM-42"
    name: str
    price: Money
    stock: int = 0
    is_returnable: bool = True  # False pour les maillots de bain, produits personnalisés...
    warranty_years: int = LEGAL_WARRANTY_YEARS  # 3 pour l'électronique et l'électroménager
    description: str = ""
    id: UUID = field(default_factory=uuid4)

    def __post_init__(self) -> None:
        self.sku = self.sku.strip().upper()
        self.name = self.name.strip()

        if not self.sku:
            raise InvalidProductError("Un produit doit avoir une référence")
        if not self.name:
            raise InvalidProductError("Un produit doit avoir un nom")
        self._ensure_valid_price(self.price)
        if self.stock < 0:
            raise InvalidProductError("Le stock ne peut pas être négatif")
        if self.warranty_years < LEGAL_WARRANTY_YEARS:
            raise InvalidProductError(
                f"La garantie ne peut pas être inférieure à {LEGAL_WARRANTY_YEARS} ans"
            )

    @property
    def is_available(self) -> bool:
        return self.stock > 0

    def remove_stock(self, quantity: int) -> None:
        """Réserver des articles, par exemple au passage d'une commande."""
        self._ensure_positive_quantity(quantity)
        if quantity > self.stock:
            raise InsufficientStockError(self.name, requested=quantity, available=self.stock)
        self.stock -= quantity

    def add_stock(self, quantity: int) -> None:
        """Réapprovisionner, ou remettre en stock après une annulation."""
        self._ensure_positive_quantity(quantity)
        self.stock += quantity

    def change_price(self, new_price: Money) -> None:
        """Les commandes déjà passées gardent l'ancien prix : il est copié dans leurs lignes."""
        self._ensure_valid_price(new_price)
        self.price = new_price

    @staticmethod
    def _ensure_valid_price(price: Money) -> None:
        if price.montant <= 0:
            raise InvalidProductError("Le prix d'un produit doit être positif")

    @staticmethod
    def _ensure_positive_quantity(quantity: int) -> None:
        if quantity < 1:
            raise InvalidProductError("La quantité doit être au moins 1")
