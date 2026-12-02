"""
Recherche dans la base de connaissances.

- chunk_document()   : découpe un document en morceaux
- TfidfRetriever     : plan B léger (n-grammes de caractères)
- EmbeddingRetriever : recherche sémantique (sentence-transformers + ChromaDB)
- get_retriever()    : retourne le moteur choisi par RAG_MODE
"""

import logging
import re
import threading
from dataclasses import dataclass
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer

from app.core.config import settings

logger = logging.getLogger("smartconnect.rag")

COLLECTION_NAME = "kb_chunks"
MAX_CHUNK_CHARS = 500


@dataclass(frozen=True)
class Chunk:
    id: str
    document_id: int | None
    title: str
    source: str | None
    text: str  # morceau préfixé par le titre du document


@dataclass(frozen=True)
class Passage:
    title: str
    source: str | None
    document_id: int | None
    text: str
    score: float  # 0 à 1


# =============================================================================
# Découpage
# =============================================================================
def split_units(content: str) -> list[str]:
    """Découpe en unités courtes : éléments de liste et phrases."""
    units: list[str] = []
    for line in content.splitlines():
        line = line.strip()
        if not line:
            continue
        for part in re.split(r"(?<=[.!?])\s+", line):
            if part.strip():
                units.append(part.strip())
    return units


def chunk_document(
    title: str,
    content: str,
    document_id: int | None = None,
    source: str | None = None,
    max_chars: int = MAX_CHUNK_CHARS,
) -> list[Chunk]:
    """Regroupe les unités en morceaux de `max_chars` caractères avec 1 unité de chevauchement."""
    units = split_units(content)
    texts: list[str] = []
    current: list[str] = []
    size = 0
    fresh = 0

    for unit in units:
        if current and size + len(unit) + 1 > max_chars:
            texts.append(" ".join(current))
            current = current[-1:]
            size = sum(len(u) + 1 for u in current)
            fresh = 0
        current.append(unit)
        size += len(unit) + 1
        fresh += 1

    if current and fresh > 0:
        texts.append(" ".join(current))

    # Un identifiant distinct par document, même lorsque document_id=None.
    prefix = str(document_id) if document_id is not None else (source or title)

    # Nettoyage du préfixe pour obtenir des IDs simples et stables.
    prefix = re.sub(r"[^a-zA-Z0-9_-]+", "_", prefix)

    return [
        Chunk(
            id=f"{prefix}-{index}",
            document_id=document_id,
            title=title,
            source=source,
            text=f"{title}\n{text}",
        )
        for index, text in enumerate(texts)
    ]


# =============================================================================
# Moteur 1 (plan B) : TF-IDF
# =============================================================================
class TfidfRetriever:
    name = "tfidf"

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._vectorizer: TfidfVectorizer | None = None
        self._matrix = None
        self._chunks: list[Chunk] = []

    def rebuild(self, chunks: list[Chunk]) -> None:
        with self._lock:
            self._chunks = list(chunks)
            if not chunks:
                self._vectorizer, self._matrix = None, None
                return
            # n-grammes de CARACTÈRES (3 à 5) à l'intérieur des mots : « consommé » et « consommation »,
            # « perdu » et « perdue », « facture » et « facturé » partagent des fragments, ce qui
            # compense l'absence de racinisation (stemming) en français. Mesuré sur nos 29 questions :
            # hit@1 0,66 avec des mots seuls -> 0,79 avec des n-grammes de caractères.
            vectorizer = TfidfVectorizer(
                analyzer="char_wb",
                ngram_range=(3, 5),
                sublinear_tf=True,
                lowercase=True,
                strip_accents="unicode",
            )
            self._matrix = vectorizer.fit_transform([chunk.text for chunk in chunks])
            self._vectorizer = vectorizer

    def search(self, query: str, k: int) -> list[Passage]:
        with self._lock:
            if self._vectorizer is None or self._matrix is None:
                return []
            query_vector = self._vectorizer.transform([query])
            # Les vecteurs TF-IDF sont normalisés : le produit scalaire EST la similarité cosinus
            scores = (self._matrix @ query_vector.T).toarray().ravel()
            order = scores.argsort()[::-1][:k]
            return [
                Passage(
                    title=self._chunks[i].title,
                    source=self._chunks[i].source,
                    document_id=self._chunks[i].document_id,
                    text=self._chunks[i].text,
                    score=float(scores[i]),
                )
                for i in order
                if scores[i] > 0
            ]

    def count(self) -> int:
        with self._lock:
            return len(self._chunks)


# =============================================================================
# Moteur 2 : embeddings + ChromaDB
# =============================================================================
class EmbeddingRetriever:
    name = "embeddings"

    def __init__(
        self, persist_dir: Path | None, collection_name: str = COLLECTION_NAME
    ) -> None:
        """persist_dir=None : base en mémoire (utilisée par l'évaluation, rien n'est écrit sur disque)."""
        self._persist_dir = persist_dir
        self._collection_name = collection_name
        self._lock = threading.RLock()
        self._client = None
        self._model = None

    # Les imports lourds sont faits À LA DEMANDE : le plan B TF-IDF n'a pas besoin de ces paquets
    def _get_client(self):
        import chromadb

        if self._client is None:
            if self._persist_dir is None:
                self._client = chromadb.EphemeralClient()
            else:
                self._persist_dir.mkdir(parents=True, exist_ok=True)
                self._client = chromadb.PersistentClient(path=str(self._persist_dir))
        return self._client

    def _get_model(self):
        from sentence_transformers import SentenceTransformer

        if self._model is None:
            logger.info(
                "Chargement du modèle d'embeddings %s (le premier chargement télécharge ~0,5 Go)…",
                settings.embedding_model,
            )
            self._model = SentenceTransformer(settings.embedding_model)
        return self._model

    def _encode(self, texts: list[str]) -> list[list[float]]:
        vectors = self._get_model().encode(
            texts, normalize_embeddings=True, show_progress_bar=False, batch_size=16
        )
        return vectors.tolist()

    def rebuild(self, chunks: list[Chunk]) -> None:
        with self._lock:
            client = self._get_client()
            try:
                client.delete_collection(self._collection_name)
            except Exception:  # noqa: BLE001 — la collection n'existait pas encore
                pass
            collection = client.get_or_create_collection(self._collection_name)
            batch_size = 32
            for start in range(0, len(chunks), batch_size):
                part = chunks[start : start + batch_size]
                collection.add(
                    ids=[chunk.id for chunk in part],
                    documents=[chunk.text for chunk in part],
                    embeddings=self._encode([chunk.text for chunk in part]),
                    metadatas=[
                        {
                            "title": chunk.title,
                            "source": chunk.source or "",
                            "document_id": chunk.document_id
                            if chunk.document_id is not None
                            else -1,
                        }
                        for chunk in part
                    ],
                )

    def search(self, query: str, k: int) -> list[Passage]:
        with self._lock:
            collection = self._get_client().get_or_create_collection(
                self._collection_name
            )
            total = collection.count()
            if total == 0:
                return []
            result = collection.query(
                query_embeddings=self._encode([query]), n_results=min(k, total)
            )

        passages = []
        for text, meta, distance in zip(
            result["documents"][0], result["metadatas"][0], result["distances"][0]
        ):
            # Vecteurs normalisés : distance euclidienne² = 2 − 2·cosinus  ->  cosinus = 1 − distance/2
            score = max(0.0, min(1.0, 1.0 - float(distance) / 2.0))
            document_id = int(meta.get("document_id", -1))
            passages.append(
                Passage(
                    title=str(meta.get("title", "")),
                    source=str(meta.get("source", "")) or None,
                    document_id=None if document_id < 0 else document_id,
                    text=text,
                    score=score,
                )
            )
        return passages

    def count(self) -> int:
        with self._lock:
            return (
                self._get_client()
                .get_or_create_collection(self._collection_name)
                .count()
            )


# =============================================================================
# Moteur actif (singleton)
# =============================================================================
_retriever: TfidfRetriever | EmbeddingRetriever | None = None
_retriever_lock = threading.Lock()


def get_retriever() -> TfidfRetriever | EmbeddingRetriever:
    global _retriever
    with _retriever_lock:
        if _retriever is None:
            _retriever = (
                TfidfRetriever()
                if settings.rag_mode == "tfidf"
                else EmbeddingRetriever(settings.chroma_dir)
            )
        return _retriever
