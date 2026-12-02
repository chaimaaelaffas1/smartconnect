"""Routes d'intelligence artificielle."""

from fastapi import APIRouter

from app.ai.classifier import classify_text
from app.core.deps import CurrentUser
from app.schemas.ai import ClassifyRequest, ClassifyResponse
from app.services.priority import compute_priority

router = APIRouter(prefix="/ai", tags=["Intelligence artificielle"])


@router.post("/classify", response_model=ClassifyResponse, summary="Classer un texte")
def classify(payload: ClassifyRequest, user: CurrentUser):
    """Retourne la catégorie prédite, la confiance, le moteur utilisé et la priorité suggérée."""
    result = classify_text(payload.text)
    return ClassifyResponse(
        category=result.category,
        confidence=result.confidence,
        suggested_priority=compute_priority(payload.text, result.category),
        engine=result.engine,
        needs_review=result.needs_review,
    )
