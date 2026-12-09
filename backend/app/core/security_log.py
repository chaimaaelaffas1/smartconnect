"""
Journal de sécurité : événements d'authentification, d'autorisation et d'abus.
Format : une ligne « événement clé=valeur clé=valeur ».  JAMAIS de mot de passe, de jeton ni de corps de requête.
"""

import hashlib
import logging
import re
from typing import Any

logger = logging.getLogger("smartconnect.security")

_MAX_VALUE_LENGTH = 80
_UNSAFE = re.compile(r"[\r\n\t=\"]")


def fingerprint(value: str) -> str:
    """Empreinte courte d'une donnée personnelle (ex. e-mail) : permet de corréler sans stocker la donnée."""
    return hashlib.sha256(value.strip().lower().encode("utf-8")).hexdigest()[:10]


def _clean(value: Any) -> str:
    """Neutralise les caractères qui permettraient de falsifier le journal (retours à la ligne, guillemets…)."""
    text = _UNSAFE.sub("_", str(value))
    return text[:_MAX_VALUE_LENGTH]


def security_log(event: str, *, level: str = "info", **fields: Any) -> None:
    """
    Écrit un événement de sécurité.
    Exemple : security_log("login_failed", level="warning", ip="127.0.0.1", email=fingerprint(email))
    """
    details = " ".join(
        f"{key}={_clean(value)}" for key, value in fields.items() if value is not None
    )
    message = f"{event} {details}".strip()
    getattr(logger, level if level in {"info", "warning", "error"} else "info")(message)
