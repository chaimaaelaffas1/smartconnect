"""Hachage des mots de passe (bcrypt) et jetons JWT (PyJWT)."""

import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta

import bcrypt
import jwt

from app.core.config import settings
from app.core.utils import utcnow

ACCESS_TOKEN = "access"
REFRESH_TOKEN = "refresh"


@dataclass(frozen=True)
class TokenData:
    """Contenu vérifié d'un jeton."""

    user_id: int
    jti: str | None  # identifiant unique (jetons de rafraîchissement)
    token_version: int | None  # version de session (jetons d'accès)


# ----------------------------------------------------------------------------
# Mots de passe
# ----------------------------------------------------------------------------
def hash_password(password: str) -> str:
    """Retourne l'empreinte bcrypt (avec sel) d'un mot de passe. Le coût vient de BCRYPT_ROUNDS."""
    password_bytes = password.encode("utf-8")
    if len(password_bytes) > 72:
        raise ValueError("Mot de passe trop long (72 octets maximum).")
    return bcrypt.hashpw(
        password_bytes, bcrypt.gensalt(rounds=settings.bcrypt_rounds)
    ).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Vérifie un mot de passe saisi contre une empreinte stockée."""
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"), hashed_password.encode("utf-8")
        )
    except ValueError:
        return False


def password_hash_needs_update(hashed_password: str) -> bool:
    """Vrai si l'empreinte a été calculée avec un coût inférieur à BCRYPT_ROUNDS (ex. "$2b$10$...")."""
    try:
        cost = int(hashed_password.split("$")[2])
    except (IndexError, ValueError):
        return False
    return cost < settings.bcrypt_rounds


# ----------------------------------------------------------------------------
# Jetons JWT
# ----------------------------------------------------------------------------
def create_access_token(user_id: int, token_version: int) -> str:
    """Jeton d'accès (courte durée). `tv` = version de session de l'utilisateur au moment de l'émission."""
    now = utcnow()
    payload = {
        "sub": str(user_id),
        "type": ACCESS_TOKEN,
        "tv": token_version,
        "iat": now,
        "exp": now + timedelta(minutes=settings.access_token_expire_minutes),
    }
    return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)


def create_refresh_token(user_id: int) -> tuple[str, str, datetime]:
    """Jeton de rafraîchissement. Retourne (jeton JWT, jti, date d'expiration)."""
    now = utcnow()
    expires_at = now + timedelta(days=settings.refresh_token_expire_days)
    jti = uuid.uuid4().hex  # 32 caractères hexadécimaux, imprévisibles
    payload = {
        "sub": str(user_id),
        "type": REFRESH_TOKEN,
        "jti": jti,
        "iat": now,
        "exp": expires_at,
    }
    return (
        jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm),
        jti,
        expires_at,
    )


def decode_token(token: str, expected_type: str) -> TokenData | None:
    """
    Vérifie la signature, l'expiration, la présence des champs obligatoires et le type du jeton.
    Retourne None si le jeton est invalide sous quelque forme que ce soit.
    """
    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[
                settings.algorithm
            ],  # liste FERMÉE : refuse "none" et les autres algorithmes
            options={
                "require": ["exp", "sub", "type"]
            },  # un jeton sans expiration est refusé
        )
    except jwt.PyJWTError:
        return None

    if payload.get("type") != expected_type:
        return None
    try:
        user_id = int(payload["sub"])
    except (KeyError, TypeError, ValueError):
        return None

    version = payload.get("tv")
    jti = payload.get("jti")
    return TokenData(
        user_id=user_id,
        jti=str(jti) if jti else None,
        token_version=version if isinstance(version, int) else None,
    )
