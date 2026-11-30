from dataclasses import dataclass

from app.domain.exceptions import CurrencyMismatchError


@dataclass(frozen=True)
class Money:
    montant: int  # les derniers chiffres sont les centimes
    devise: str

    def __add__(self, money: Money):
        if self.devise != money.devise:
            raise CurrencyMismatchError()
        montant = self.montant + money.montant
        return Money(montant, self.devise)

    def __mul__(self, nb: int):
        montant = self.montant * nb
        return Money(montant, self.devise)
