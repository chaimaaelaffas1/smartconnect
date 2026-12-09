"""Hachage des mots de passe (bcrypt) et gestion des jetons JWT (PyJWT)."""

from datetime import timedelta

import bcrypt
import jwt

from app.core.config import settings
from app.core.utils import utcnow

ACCESS_TOKEN = "access"
REFRESH_TOKEN = "refresh"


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


def password_hash_needs_update(hashed_password: str) -> bool:
    """Vrai si l'empreinte a été calculée avec un coût inférieur à BCRYPT_ROUNDS (ex. "$2b$10$...")."""
    try:
        cost = int(hashed_password.split("$")[2])
    except (IndexError, ValueError):
        return False
    return cost < settings.bcrypt_rounds


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Vérifie un mot de passe saisi contre une empreinte stockée."""
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"), hashed_password.encode("utf-8")
        )
    except ValueError:
        # Empreinte invalide ou mot de passe trop long : on répond simplement "faux".
        return False


# ----------------------------------------------------------------------------
# Jetons JWT
# ----------------------------------------------------------------------------
def _create_token(user_id: int, token_type: str, expires_delta: timedelta) -> str:
    now = utcnow()
    payload = {
        "sub": str(user_id),  # la norme impose que "sub" soit une chaîne
        "type": token_type,  # empêche d'utiliser un refresh token comme access token
        "iat": now,
        "exp": now + expires_delta,
    }
    return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)


def create_access_token(user_id: int) -> str:
    return _create_token(
        user_id, ACCESS_TOKEN, timedelta(minutes=settings.access_token_expire_minutes)
    )


def create_refresh_token(user_id: int) -> str:
    return _create_token(
        user_id, REFRESH_TOKEN, timedelta(days=settings.refresh_token_expire_days)
    )


def decode_token(token: str, expected_type: str) -> int | None:
    """
    Vérifie la signature, l'expiration et le type du jeton.
    Retourne l'id de l'utilisateur, ou None si le jeton est invalide.
    """
    try:
        payload = jwt.decode(
            token, settings.secret_key, algorithms=[settings.algorithm]
        )
    except jwt.PyJWTError:  # signature invalide, jeton expiré, format incorrect...
        return None

    if payload.get("type") != expected_type:
        return None
    try:
        return int(payload["sub"])
    except (KeyError, TypeError, ValueError):
        return None
