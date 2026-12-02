"""Routes d'intelligence artificielle : classification et statut des moteurs."""

from fastapi import APIRouter

from app.ai.classifier import classify_text, get_classifier_info
from app.ai.llm import get_llm_info
from app.core.deps import AdminUser, CurrentUser, DbSession
from app.schemas.ai import AiStatusRead, ClassifyRequest, ClassifyResponse
from app.services import kb_service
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


@router.get("/status", response_model=AiStatusRead, summary="État des moteurs d'IA")
def ai_status(admin: AdminUser, db: DbSession):
    """Classifieur (moteur, métriques), recherche (mode, documents, morceaux) et modèle de langage."""
    return AiStatusRead(
        classifier=get_classifier_info(),
        rag=kb_service.index_status(db),
        llm=get_llm_info(),
    )
