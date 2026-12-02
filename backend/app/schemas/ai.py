from typing import Annotated

from pydantic import BaseModel, StringConstraints


class ClassifyRequest(BaseModel):
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=10, max_length=3000)]


class ClassifyResponse(BaseModel):
    category: str
    confidence: float
    suggested_priority: str
    engine: str          # "ml" ou "rules"
    needs_review: bool   # confiance faible : à faire vérifier par un humain
