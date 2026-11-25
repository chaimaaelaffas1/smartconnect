"""Configuration de la journalisation de l'application."""

import logging


def setup_logging() -> None:
    """Journaux lisibles dans le terminal : heure, niveau, source, message."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)-7s %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )
    # Le journal de SQLAlchemy est très bavard : on ne garde que les avertissements
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
