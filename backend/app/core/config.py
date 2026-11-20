"""
Configuration de l'application, lue depuis backend/.env et les variables d'environnement.
Utilisation :  from app.core.config import settings
"""

from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/app/core/config.py  ->  parents[2] = dossier "backend"
BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    # Où lire les variables : fichier backend/.env (les variables système ont priorité)
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",  # ignore les variables inconnues du .env
    )

    # --- Application ---
    app_name: str = "SmartConnect API"
    app_version: str = "0.3.0"

    # --- Base de données ---
    database_url: str  # obligatoire
    test_database_url: str | None = None

    # --- Sécurité JWT ---
    secret_key: str  # obligatoire
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7

    # --- CORS ---
    cors_origins: str = "http://localhost:5173"

    # --- IA ---
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5:3b"
    chroma_path: str = "./data/chroma"
    classifier_path: str = "./models_store/classifier.joblib"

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


settings = Settings()
