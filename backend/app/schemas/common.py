"""Types et schémas partagés par plusieurs modules."""

from decimal import Decimal
from typing import Annotated, Generic, TypeVar

from pydantic import BaseModel, PlainSerializer

# Les décimaux (Decimal) sont stockés exactement en base, mais JSON n'a pas de type Decimal.
# Par défaut Pydantic les envoie sous forme de CHAÎNE ("49.00"), peu pratique pour le front.
# Ce type les convertit en NOMBRE (49.0) uniquement à l'envoi du JSON.
DecimalNumber = Annotated[
    Decimal,
    PlainSerializer(lambda value: float(value), return_type=float, when_used="json"),
]

T = TypeVar("T")


class Page(BaseModel, Generic[T]):
    """Réponse paginée standard de l'API"""

    items: list[T]
    total: int  # nombre total d'éléments (toutes pages confondues)
    page: int  # page courante (à partir de 1)
    page_size: int  # nombre d'éléments par page
