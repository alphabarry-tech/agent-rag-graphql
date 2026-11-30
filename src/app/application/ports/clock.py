from datetime import datetime
from typing import Protocol


class Clock(Protocol):
    """Donne l'heure actuelle. L'application utilise l'horloge système,
    les tests une horloge figée qu'ils peuvent avancer à volonté."""

    def now(self) -> datetime: ...
