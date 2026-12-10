"""
Configuration pytest : fournit des variables d'environnement factices AVANT l'import de l'application.
Ces tests unitaires n'ont besoin NI de PostgreSQL NI d'Ollama NI de modèle téléchargé.
"""

import os

# setdefault : ne remplace pas une configuration déjà fournie (par exemple par Docker)
os.environ.setdefault(
    "DATABASE_URL", "postgresql+psycopg2://test:test@localhost:5432/test"
)
os.environ.setdefault("SECRET_KEY", "x" * 64)
os.environ.setdefault("BCRYPT_ROUNDS", "4")  # tests rapides
os.environ.setdefault("RATE_LIMIT_ENABLED", "true")
os.environ.setdefault("APP_ENV", "development")
