from dataclasses import dataclass

from app.domain.exceptions import InvalidAddressError


@dataclass(frozen=True)
class Address:
    """Objet valeur : une adresse est définie uniquement par ses champs."""

    street: str  # "12 bis rue de la Paix" : le numéro fait partie de la rue
    postal_code: str  # texte : "01000" doit garder son zéro
    city: str
    country: str  # code ISO à deux lettres : "FR", "BE"...

    def __post_init__(self) -> None:
        for name in ("street", "postal_code", "city"):
            if not getattr(self, name).strip():
                raise InvalidAddressError(f"Le champ « {name} » de l'adresse est obligatoire")
        if len(self.country) != 2 or not self.country.isupper():
            raise InvalidAddressError("Le pays doit être un code à deux lettres, par exemple FR")
