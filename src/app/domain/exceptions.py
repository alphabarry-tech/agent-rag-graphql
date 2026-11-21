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
