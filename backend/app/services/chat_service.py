"""Chatbot : orchestration du RAG (recherche -> prompt -> modèle ou réponse extractive) et historique."""

import logging

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.ai import llm
from app.ai.prompting import (
    FALLBACK_ANSWER,
    NO_INFO_TOKEN,
    build_messages,
    build_retrieval_query,
    extractive_answer,
    sources_from,
)
from app.ai.rag import Passage
from app.core.constants import ChatRole
from app.core.config import settings
from app.core.exceptions import NotFoundError, ServiceUnavailableError
from app.core.utils import utcnow
from app.models import ChatMessage, ChatSession, User
from app.services import kb_service

logger = logging.getLogger("smartconnect.chat")


# =============================================================================
# Conversations
# =============================================================================
def get_session_for_user(db: Session, session_id: int, user: User) -> ChatSession:
    """Une conversation n'est visible que par son propriétaire : sinon 404 (on ne révèle rien)."""
    session = db.scalar(
        select(ChatSession)
        .options(selectinload(ChatSession.messages))
        .where(ChatSession.id == session_id, ChatSession.user_id == user.id)
    )
    if session is None:
        raise NotFoundError("Conversation introuvable.")
    return session


def list_sessions(db: Session, user: User) -> list[dict]:
    sessions = db.scalars(
        select(ChatSession)
        .options(selectinload(ChatSession.messages))
        .where(ChatSession.user_id == user.id)
        .order_by(ChatSession.id.desc())
        .limit(50)
    ).all()
    result = []
    for session in sessions:
        first_question = next(
            (m.content for m in session.messages if m.role == ChatRole.USER.value),
            "Nouvelle conversation",
        )
        result.append(
            {
                "id": session.id,
                "created_at": session.created_at,
                "title": first_question[:60],
                "message_count": len(session.messages),
            }
        )
    return result


def delete_session(db: Session, session_id: int, user: User) -> None:
    session = get_session_for_user(db, session_id, user)
    db.delete(session)  # les messages sont supprimés en cascade
    db.commit()


# =============================================================================
# Réponse
# =============================================================================
def _generate_answer(
    question: str, relevant: list[Passage], history: list[tuple[str, str]]
) -> tuple[str, str, bool]:
    """Retourne (texte, mode, repli) où mode vaut "llm", "extractive" ou "none"."""
    if not relevant:
        return FALLBACK_ANSWER, "none", True

    if settings.llm_mode == "ollama":
        try:
            generated = llm.generate(build_messages(question, relevant, history))
        except llm.LLMUnavailableError as exc:
            logger.warning(
                "Modèle de langage indisponible (%s) : réponse extractive.", exc
            )
        else:
            if NO_INFO_TOKEN in generated:
                # Le modèle estime que le contexte ne permet pas de répondre : repli honnête
                return FALLBACK_ANSWER, "none", True
            return generated, "llm", False

    return extractive_answer(relevant), "extractive", False


def answer(db: Session, user: User, message: str, session_id: int | None) -> dict:
    # 1) Conversation
    if session_id is None:
        session = ChatSession(user_id=user.id)
        db.add(session)
        db.flush()  # obtient l'identifiant
        history_messages: list[ChatMessage] = []
    else:
        session = get_session_for_user(db, session_id, user)
        history_messages = list(session.messages)

    question_time = utcnow()
    history = [(m.role, m.content) for m in history_messages]

    # 2-3) Recherche dans la base de connaissances
    query = build_retrieval_query(
        message, [content for role, content in history if role == ChatRole.USER.value]
    )
    try:
        _, relevant = kb_service.search(db, query)
    except ImportError as exc:
        db.rollback()
        logger.error("Moteur de recherche mal installé : %s", exc)
        raise ServiceUnavailableError(
            "Le moteur de recherche n'est pas installé. Utilisez RAG_MODE=tfidf dans backend/.env."
        ) from exc
    except Exception as exc:  # noqa: BLE001 — index corrompu, modèle d'embeddings introuvable, etc.
        db.rollback()
        logger.exception("Recherche dans la base de connaissances impossible")
        raise ServiceUnavailableError(
            "La recherche dans la base de connaissances est indisponible pour le moment."
        ) from exc

    # 4) Génération (ou repli)
    text, mode, fallback = _generate_answer(message, relevant, history)
    sources = [] if fallback else sources_from(relevant)

    # 5) Enregistrement. Les dates sont explicites : sinon les deux lignes ont la même heure
    #    (PostgreSQL utilise l'heure de début de transaction) et leur ordre serait indéterminé.
    db.add(
        ChatMessage(
            session_id=session.id,
            role=ChatRole.USER.value,
            content=message,
            created_at=question_time,
        )
    )
    db.add(
        ChatMessage(
            session_id=session.id,
            role=ChatRole.ASSISTANT.value,
            content=text,
            sources=sources or None,
            created_at=utcnow(),
        )
    )
    db.commit()

    return {
        "session_id": session.id,
        "answer": text,
        "sources": sources,
        "fallback": fallback,
        "mode": mode,
    }
