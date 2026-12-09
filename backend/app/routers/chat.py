"""Chatbot RAG — réservé aux clients."""

from fastapi import APIRouter, Response

from app.core.deps import ClientUser, DbSession
from app.schemas.chat import (
    ChatRequest,
    ChatResponse,
    ChatSessionDetail,
    ChatSessionRead,
)
from app.services import chat_service

from fastapi import APIRouter, Depends, Response

from app.core.rate_limit import CHAT_USER_LIMITER, limit_by_user


router = APIRouter(prefix="/chat", tags=["Chatbot"])


@router.post(
    "",
    response_model=ChatResponse,
    summary="Poser une question à l'assistant",
    dependencies=[Depends(limit_by_user("chat", CHAT_USER_LIMITER))],
)
def chat(payload: ChatRequest, user: ClientUser, db: DbSession):
    """
    Répond à partir de la **base de connaissances** (RAG). Peut prendre plusieurs secondes :
    la première réponse charge le modèle en mémoire.
    """
    return chat_service.answer(db, user, payload.message, payload.session_id)


@router.get(
    "/sessions", response_model=list[ChatSessionRead], summary="Mes conversations"
)
def list_sessions(user: ClientUser, db: DbSession):
    return chat_service.list_sessions(db, user)


@router.get(
    "/sessions/{session_id}",
    response_model=ChatSessionDetail,
    summary="Messages d'une conversation",
)
def get_session(session_id: int, user: ClientUser, db: DbSession):
    return chat_service.get_session_for_user(db, session_id, user)


@router.delete(
    "/sessions/{session_id}", status_code=204, summary="Supprimer une conversation"
)
def delete_session(session_id: int, user: ClientUser, db: DbSession):
    chat_service.delete_session(db, session_id, user)
    return Response(status_code=204)
