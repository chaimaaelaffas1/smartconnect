"""Base de connaissances du chatbot — réservée à l'administrateur."""

from fastapi import APIRouter, Response

from app.core.deps import AdminUser, DbSession
from app.schemas.kb import KbDocumentCreate, KbDocumentRead, ReindexResult
from app.services import kb_service

router = APIRouter(prefix="/kb", tags=["Base de connaissances (admin)"])


@router.get(
    "/documents", response_model=list[KbDocumentRead], summary="Lister les documents"
)
def list_documents(admin: AdminUser, db: DbSession):
    return kb_service.list_documents(db)


@router.post(
    "/documents",
    response_model=KbDocumentRead,
    status_code=201,
    summary="Ajouter un document",
)
def create_document(payload: KbDocumentCreate, admin: AdminUser, db: DbSession):
    """Le document est enregistré ; l'index de recherche est à reconstruire (`POST /kb/reindex`)."""
    return kb_service.create_document(db, payload.title, payload.content)


@router.delete(
    "/documents/{document_id}", status_code=204, summary="Supprimer un document"
)
def delete_document(document_id: int, admin: AdminUser, db: DbSession):
    kb_service.delete_document(db, document_id)
    return Response(status_code=204)


@router.post(
    "/reindex",
    response_model=ReindexResult,
    summary="Reconstruire l'index de recherche",
)
def reindex(admin: AdminUser, db: DbSession):
    """Peut prendre quelques secondes en mode embeddings."""
    return kb_service.reindex(db)
