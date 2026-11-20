"""Configuration d'Alembic : lui indique où est la base et quels sont les modèles."""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from app.core.config import settings
from app.db.base import Base
import app.models  # noqa: F401  (enregistre tous les modèles dans Base.metadata)

config = context.config

# Configuration des logs d'Alembic (définie dans alembic.ini)
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# L'URL de la base vient de notre .env (et non d'alembic.ini).
# Le "%" doit être doublé car alembic.ini utilise le format ConfigParser.
config.set_main_option("sqlalchemy.url", settings.database_url.replace("%", "%%"))

# Métadonnées que Alembic compare avec la base réelle
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Mode 'offline' : génère le SQL sans se connecter (rarement utilisé)."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Mode normal : se connecte à PostgreSQL et applique les migrations."""
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,  # détecte aussi les changements de type de colonne
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
