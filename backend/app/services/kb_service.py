"""Base de connaissances : documents (PostgreSQL), indexation et recherche."""

import logging
import time

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ai.rag import Chunk, Passage, chunk_document, get_retriever
from app.core.config import settings
from app.core.exceptions import ConflictError, NotFoundError
from app.core.utils import utcnow
from app.models import KbDocument

logger = logging.getLogger("smartconnect.kb")

# État en mémoire de l'index (réinitialisé au redémarrage du serveur)
_index_state: dict = {"stale": False, "last_indexed_at": None, "last_duration_ms": None}


# =============================================================================
# Documents
# =============================================================================
def list_documents(db: Session) -> list[KbDocument]:
    return list(db.scalars(select(KbDocument).order_by(KbDocument.title)).all())


def create_document(
    db: Session, title: str, content: str, source: str | None = None
) -> KbDocument:
    title = title.strip()
    if db.scalar(
        select(KbDocument.id).where(func.lower(KbDocument.title) == title.lower())
    ):
        raise ConflictError("Un document porte déjà ce titre.")
    document = KbDocument(
        title=title, content=content.strip(), source=source or "ajout manuel"
    )
    db.add(document)
    db.commit()
    db.refresh(document)
    _after_change(db)
    return document


def delete_document(db: Session, document_id: int) -> None:
    document = db.get(KbDocument, document_id)
    if document is None:
        raise NotFoundError("Document introuvable.")
    db.delete(document)
    db.commit()
    _after_change(db)


def _after_change(db: Session) -> None:
    """Après une modification : l'index est périmé. Le plan B TF-IDF est reconstruit tout de suite (instantané)."""
    _index_state["stale"] = True
    if settings.rag_mode == "tfidf":
        reindex(db)


# =============================================================================
# Indexation
# =============================================================================
def build_chunks(db: Session) -> list[Chunk]:
    chunks: list[Chunk] = []
    for document in list_documents(db):
        chunks.extend(
            chunk_document(
                document.title, document.content, document.id, document.source
            )
        )
    return chunks


def reindex(db: Session) -> dict:
    """Reconstruit l'index à partir des documents de PostgreSQL."""
    started = time.perf_counter()
    chunks = build_chunks(db)
    get_retriever().rebuild(chunks)
    duration_ms = round((time.perf_counter() - started) * 1000)

    _index_state.update(
        stale=False,
        last_indexed_at=utcnow().isoformat(timespec="seconds"),
        last_duration_ms=duration_ms,
    )
    documents = db.scalar(select(func.count(KbDocument.id))) or 0
    logger.info(
        "Index reconstruit : %d documents, %d morceaux, %d ms (%s)",
        documents,
        len(chunks),
        duration_ms,
        settings.rag_mode,
    )
    return {
        "documents": documents,
        "chunks": len(chunks),
        "mode": settings.rag_mode,
        "duration_ms": duration_ms,
    }


def ensure_index(db: Session) -> None:
    """Construit l'index s'il est vide alors que des documents existent (premier usage)."""
    retriever = get_retriever()
    if (
        retriever.count() == 0
        and (db.scalar(select(func.count(KbDocument.id))) or 0) > 0
    ):
        logger.info(
            "Index vide : construction automatique (cela peut prendre quelques secondes)…"
        )
        reindex(db)


def index_status(db: Session) -> dict:
    """État de l'index. Ne plante jamais : si le moteur est mal installé, l'erreur est indiquée dans « error »."""
    status = {
        "mode": settings.rag_mode,
        "embedding_model": settings.embedding_model
        if settings.rag_mode == "embeddings"
        else None,
        "documents": db.scalar(select(func.count(KbDocument.id))) or 0,
        "chunks": None,
        "index_stale": bool(_index_state["stale"]),
        "last_indexed_at": _index_state["last_indexed_at"],
        "min_score": settings.effective_rag_min_score,
        "error": None,
    }
    try:
        status["chunks"] = get_retriever().count()
    except Exception as exc:  # noqa: BLE001 — ex. chromadb non installé
        logger.warning("Moteur de recherche indisponible : %s", exc)
        status["error"] = (
            f"{type(exc).__name__} : moteur de recherche indisponible (voir RAG_MODE=tfidf)"
        )
    return status


# =============================================================================
# Recherche
# =============================================================================
def search(db: Session, query: str) -> tuple[list[Passage], list[Passage]]:
    """
    Retourne (tous les passages trouvés, passages jugés PERTINENTS).
    Pertinent = score >= seuil (RAG_MIN_SCORE, ou valeur par défaut du mode).
    """
    ensure_index(db)
    passages = get_retriever().search(query, settings.rag_top_k)
    relevant = [p for p in passages if p.score >= settings.effective_rag_min_score]
    return passages, relevant
