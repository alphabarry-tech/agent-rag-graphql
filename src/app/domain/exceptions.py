"""Exceptions métier du domaine.

Elles parlent le langage du métier, jamais celui de HTTP ou GraphQL.
C'est l'adaptateur (REST, GraphQL) qui les traduira (ex : 404, 409, 422).
"""


class DomainError(Exception):
    """Classe mère : permet d'attraper toutes les erreurs métier d'un coup."""


class InvalidDocumentError(DomainError):
    """Une règle de validation du document n'est pas respectée."""


class DocumentArchivedError(DomainError):
    """Action interdite car le document est archivé."""


class DocumentNotFoundError(DomainError):
    """Aucun document ne correspond à l'identifiant demandé."""

    def __init__(self, document_id: object) -> None:
        super().__init__(f"Document {document_id} introuvable")
        self.document_id = document_id  # gardé pour que l'adaptateur puisse l'utiliser


class DocumentAlreadyExistsError(DomainError):
    """Un document avec ce titre existe déjà (règle d'unicité)."""

    def __init__(self, title: str) -> None:
        super().__init__(f"Un document intitulé '{title}' existe déjà")
        self.title = title


class CurrencyMismatchError(DomainError):
    """Impossible de combiner deux montants de devises différentes."""


class InvalidAddressError(DomainError):
    """L'adresse est incomplète ou mal formée."""


class InvalidOrderError(DomainError):
    """La commande ne respecte pas une règle de création."""


class InvalidOrderTransitionError(DomainError):
    """Le statut actuel de la commande interdit cette action."""


class OrderCannotBeCancelledError(DomainError):
    """La commande ne peut plus être annulée."""


class ReturnNotAllowedError(DomainError):
    """La demande de retour ne respecte pas la politique de retour."""


class InvalidProductError(DomainError):
    """Le produit ne respecte pas une règle du catalogue."""


class InsufficientStockError(DomainError):
    """Le stock ne suffit pas pour la quantité demandée."""

    def __init__(self, product_name: str, *, requested: int, available: int) -> None:
        super().__init__(
            f"Stock insuffisant pour « {product_name} » : "
            f"{requested} demandé(s), {available} disponible(s)"
        )
        self.product_name = product_name
        self.requested = requested
        self.available = available


class InvalidCustomerError(DomainError):
    """Les informations du client sont incomplètes ou invalides."""


class ProductNotFoundError(DomainError):
    def __init__(self, product_id: object) -> None:
        super().__init__(f"Produit {product_id} introuvable")
        self.product_id = product_id


class ProductAlreadyExistsError(DomainError):
    def __init__(self, sku: str) -> None:
        super().__init__(f"Un produit avec la référence {sku} existe déjà")
        self.sku = sku


class CustomerNotFoundError(DomainError):
    def __init__(self, customer_id: object) -> None:
        super().__init__(f"Client {customer_id} introuvable")
        self.customer_id = customer_id


class CustomerAlreadyExistsError(DomainError):
    def __init__(self, email: str) -> None:
        super().__init__(f"Un client avec l'adresse {email} existe déjà")
        self.email = email


class OrderNotFoundError(DomainError):
    def __init__(self, order_id: object) -> None:
        super().__init__(f"Commande {order_id} introuvable")
        self.order_id = order_id
