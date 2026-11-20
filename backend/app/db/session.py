"""Engine SQLAlchemy, fabrique de sessions et dépendance get_db."""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings

# pool_pre_ping=True : teste la connexion avant de l'utiliser
# (évite les erreurs après une longue inactivité).
engine = create_engine(settings.database_url, pool_pre_ping=True)

# autoflush=False : on contrôle nous-mêmes quand les changements sont envoyés à la base.
# expire_on_commit=False : les objets restent lisibles après commit().
SessionLocal = sessionmaker(
    bind=engine, autoflush=False, autocommit=False, expire_on_commit=False
)


def get_db() -> Generator[Session, None, None]:
    """Fournit une session à une requête, puis la ferme (même en cas d'erreur)."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
