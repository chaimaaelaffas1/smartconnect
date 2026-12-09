"""
Configuration de l'application, lue depuis backend/.env et les variables d'environnement.
Utilisation :  from app.core.config import settings

SÉCURITÉ : en APP_ENV=production, l'application REFUSE de démarrer si la configuration est dangereuse.
"""

from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/app/core/config.py  ->  parents[2] = dossier "backend"
BASE_DIR = Path(__file__).resolve().parents[2]

# Le cookie de rafraîchissement n'est envoyé QUE vers ces routes (voir session_service.py)
REFRESH_COOKIE_PATH = "/api/v1/auth"


def resolve_path(value: str) -> Path:
    """Chemin absolu ; un chemin relatif est interprété par rapport au dossier backend."""
    path = Path(value)
    return path if path.is_absolute() else (BASE_DIR / path).resolve()


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",  # ignore les variables inconnues du .env
    )

    # --- Application ---
    app_name: str = "SmartConnect API"
    app_version: str = "0.7.0"
    app_env: Literal["development", "production"] = "development"
    docs_enabled: bool = True  # /docs, /redoc, /openapi.json

    # --- Base de données ---
    database_url: str  # obligatoire
    test_database_url: str | None = None  # utilisée en phase 08

    # --- Jetons JWT ---
    secret_key: str  # obligatoire
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7

    # --- Sessions et cookies ---
    refresh_cookie_name: str = "smartconnect_refresh"
    cookie_secure: bool = False  # True en production (HTTPS obligatoire)
    cookie_samesite: Literal["lax", "strict", "none"] = "lax"
    refresh_reuse_grace_seconds: int = (
        10  # tolérance pour deux onglets qui rafraîchissent en même temps
    )
    bcrypt_rounds: int = Field(
        default=12, ge=4, le=15
    )  # coût du hachage des mots de passe

    # --- CORS ---
    cors_origins: str = "http://localhost:5173"

    # --- Protection contre les abus ---
    rate_limit_enabled: bool = True
    login_max_failures: int = 5  # échecs avant verrouillage (par IP + e-mail)
    login_lockout_seconds: int = 900  # durée de la fenêtre / du verrouillage (15 min)
    rate_limit_register_per_hour: int = 20
    rate_limit_chat_per_minute: int = 12
    rate_limit_ticket_per_hour: int = 20
    rate_limit_global_per_minute: int = 300
    trust_proxy_headers: bool = (
        False  # True SEULEMENT derrière un proxy de confiance (X-Forwarded-For)
    )
    max_request_body_bytes: int = 1_000_000
    hsts_enabled: bool = False  # True en production (HTTPS)

    # --- IA : classifieur ---
    classifier_path: str = "./models_store/classifier.joblib"
    classifier_confidence_threshold: float = 0.45  # en dessous : catégorie "other"

    # --- IA : RAG et chatbot ---
    rag_mode: Literal["embeddings", "tfidf"] = "embeddings"
    llm_mode: Literal["ollama", "extractive"] = "ollama"
    embedding_model: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    chroma_path: str = "./data/chroma"
    rag_top_k: int = 3
    rag_min_score: float | None = None
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5:3b"
    llm_timeout_seconds: int = 120
    chat_history_messages: int = 6

    # ------------------------------------------------------------------
    # Validations
    # ------------------------------------------------------------------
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

    @model_validator(mode="after")
    def no_wildcard_cors(self) -> "Settings":
        """Avec des cookies (credentials), le joker « * » est interdit par la norme ET dangereux."""
        if "*" in self.cors_origins_list:
            raise ValueError(
                "CORS_ORIGINS ne doit jamais contenir « * » : liste les origines exactes."
            )
        return self

    @model_validator(mode="after")
    def check_production_settings(self) -> "Settings":
        """En production, une configuration dangereuse empêche le démarrage."""
        if self.app_env != "production":
            return self
        problems: list[str] = []
        if not self.cookie_secure:
            problems.append("COOKIE_SECURE doit être true")
        if self.cookie_samesite == "none" and not self.cookie_secure:
            problems.append("SameSite=none exige COOKIE_SECURE=true")
        if not self.hsts_enabled:
            problems.append("HSTS_ENABLED doit être true")
        if self.docs_enabled:
            problems.append("DOCS_ENABLED doit être false")
        if not self.rate_limit_enabled:
            problems.append("RATE_LIMIT_ENABLED doit être true")
        if any(not origin.startswith("https://") for origin in self.cors_origins_list):
            problems.append(
                "CORS_ORIGINS ne doit contenir que des origines https:// exactes"
            )
        if problems:
            raise ValueError(
                "Configuration de production dangereuse : " + " ; ".join(problems)
            )
        return self

    # ------------------------------------------------------------------
    # Valeurs calculées
    # ------------------------------------------------------------------
    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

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
        return self.classifier_file.with_suffix(".meta.json")

    @property
    def chroma_dir(self) -> Path:
        return resolve_path(self.chroma_path)

    @property
    def effective_rag_min_score(self) -> float:
        if self.rag_min_score is not None:
            return self.rag_min_score
        return 0.35 if self.rag_mode == "embeddings" else 0.20


settings = Settings()
