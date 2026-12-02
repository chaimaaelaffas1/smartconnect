"""
Configuration de l'application, lue depuis backend/.env et les variables d'environnement.
Utilisation :  from app.core.config import settings
"""

from pathlib import Path
from typing import Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/app/core/config.py  ->  parents[2] = dossier "backend"
BASE_DIR = Path(__file__).resolve().parents[2]


def resolve_path(value: str) -> Path:
    """Chemin absolu ; un chemin relatif est interprété par rapport au dossier backend."""
    path = Path(value)
    return path if path.is_absolute() else (BASE_DIR / path).resolve()


class Settings(BaseSettings):
    # Où lire les variables : fichier backend/.env (les variables système ont priorité)
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",  # ignore les variables inconnues du .env
    )

    # --- Application ---
    app_name: str = "SmartConnect API"
    app_version: str = "0.6.0"

    # --- Base de données ---
    database_url: str  # obligatoire
    test_database_url: str | None = None  # utilisée en phase 08

    # --- Sécurité JWT ---
    secret_key: str  # obligatoire
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7

    # --- CORS ---
    cors_origins: str = "http://localhost:5173"

    # --- IA : classifieur ---
    classifier_path: str = "./models_store/classifier.joblib"
    classifier_confidence_threshold: float = 0.45  # en dessous : catégorie "other"

    # --- IA : RAG et chatbot ---
    rag_mode: Literal["embeddings", "tfidf"] = "embeddings"  # "tfidf" = plan B léger
    llm_mode: Literal["ollama", "extractive"] = "ollama"  # "extractive" = sans modèle
    embedding_model: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    chroma_path: str = "./data/chroma"
    rag_top_k: int = 3  # nombre de passages retenus
    rag_min_score: float | None = (
        None  # seuil de pertinence ; None = valeur par défaut du mode
    )
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5:3b"
    llm_timeout_seconds: int = 120  # la 1re réponse charge le modèle : peut être longue
    chat_history_messages: int = 6  # messages précédents fournis au modèle

    @field_validator("secret_key")
    @classmethod
    def secret_key_must_be_strong(cls, value: str) -> str:
        """Refuse une clé trop courte ou restée à la valeur d'exemple."""
        if len(value) < 32 or "CHANGE_ME" in value or "COLLE_ICI" in value:
            raise ValueError(
                "SECRET_KEY trop faible : génère-en une avec "
                'python -c "import secrets; print(secrets.token_urlsafe(64))"'
            )
        return value

    @property
    def cors_origins_list(self) -> list[str]:
        """Transforme 'http://a,http://b' en ['http://a', 'http://b']."""
        return [
            origin.strip() for origin in self.cors_origins.split(",") if origin.strip()
        ]

    @property
    def classifier_file(self) -> Path:
        return resolve_path(self.classifier_path)

    @property
    def classifier_meta_file(self) -> Path:
        """Fichier de métadonnées écrit à l'entraînement (métriques, date, versions)."""
        return self.classifier_file.with_suffix(".meta.json")

    @property
    def chroma_dir(self) -> Path:
        return resolve_path(self.chroma_path)

    @property
    def effective_rag_min_score(self) -> float:
        """
        Seuil de pertinence : les scores de similarité n'ont pas la même échelle selon la méthode.
        Valeurs par défaut à CALIBRER avec ai_training.evaluate_rag (étape 9).
        """
        if self.rag_min_score is not None:
            return self.rag_min_score
        return 0.35 if self.rag_mode == "embeddings" else 0.20


settings = Settings()
