"""
Sessions : émission, rotation, révocation des jetons de rafraîchissement.

Le jeton de rafraîchissement voyage dans un cookie HttpOnly ; chaque émission est enregistrée en base
(table refresh_tokens), ce qui permet de le RÉVOQUER (déconnexion, vol détecté, changement de mot de passe).
"""

import secrets
from datetime import timedelta

from fastapi import Response
from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app.core.config import REFRESH_COOKIE_PATH, settings
from app.core.exceptions import UnauthorizedError
from app.core.security import (
    REFRESH_TOKEN,
    create_access_token,
    create_refresh_token,
    decode_token,
)
from app.core.security_log import security_log
from app.core.utils import utcnow
from app.models import RefreshToken, User

INVALID_SESSION = "Session invalide ou expirée."


# =============================================================================
# Cookie
# =============================================================================
def _set_refresh_cookie(response: Response, token: str, expires_at) -> None:
    max_age = max(0, int((expires_at - utcnow()).total_seconds()))
    response.set_cookie(
        key=settings.refresh_cookie_name,
        value=token,
        max_age=max_age,
        httponly=True,  # invisible pour JavaScript
        secure=settings.cookie_secure,  # HTTPS seulement (production)
        samesite=settings.cookie_samesite,  # pas d'envoi lors de requêtes venant d'un autre site
        path=REFRESH_COOKIE_PATH,  # envoyé UNIQUEMENT vers /api/v1/auth/*
    )


def clear_refresh_cookie(response: Response) -> None:
    response.delete_cookie(
        key=settings.refresh_cookie_name,
        path=REFRESH_COOKIE_PATH,  # doit être identique à celui de la création
        secure=settings.cookie_secure,
        httponly=True,
        samesite=settings.cookie_samesite,
    )


# =============================================================================
# Émission, rotation, révocation
# =============================================================================
def issue_session(
    db: Session,
    user: User,
    response: Response,
    *,
    ip: str | None,
    user_agent: str | None,
) -> str:
    """Ouvre une session : enregistre un jeton de rafraîchissement, pose le cookie, retourne le jeton d'accès."""
    refresh_jwt, jti, expires_at = create_refresh_token(user.id)
    db.add(
        RefreshToken(
            jti=jti,
            user_id=user.id,
            expires_at=expires_at,
            user_agent=(user_agent or "")[:200] or None,
            ip=ip,
        )
    )
    db.commit()
    _set_refresh_cookie(response, refresh_jwt, expires_at)

    if secrets.randbelow(20) == 0:  # ménage occasionnel (1 connexion sur 20)
        purge_old_tokens(db)
    return create_access_token(user.id, user.token_version)


def rotate_session(
    db: Session,
    presented_token: str,
    response: Response,
    *,
    ip: str | None,
    user_agent: str | None,
) -> str:
    """
    Échange un jeton de rafraîchissement valide contre une NOUVELLE paire (rotation).
    Lève UnauthorizedError si le jeton est invalide, expiré, révoqué ou réutilisé.
    """
    data = decode_token(presented_token, REFRESH_TOKEN)
    if data is None or not data.jti:
        raise UnauthorizedError(INVALID_SESSION)

    # with_for_update() : verrouille la ligne, pour que deux requêtes simultanées soient traitées l'une après l'autre
    row = db.scalar(
        select(RefreshToken).where(RefreshToken.jti == data.jti).with_for_update()
    )
    if row is None or row.user_id != data.user_id:
        raise UnauthorizedError(INVALID_SESSION)

    now = utcnow()

    if row.revoked_at is not None:
        age = (now - row.revoked_at).total_seconds()
        if row.replaced_by_jti and age <= settings.refresh_reuse_grace_seconds:
            # Cas bénin probable : deux onglets ont rafraîchi en même temps. On refuse sans punir.
            security_log(
                "refresh_race_ignored", level="warning", user_id=row.user_id, ip=ip
            )
            raise UnauthorizedError(INVALID_SESSION)
        # Jeton DÉJÀ remplacé (ou révoqué) et présenté hors tolérance : vol probable.
        owner = db.get(User, row.user_id)
        if owner is not None:
            revoke_all_sessions(db, owner)
        security_log(
            "refresh_reuse_detected", level="error", user_id=row.user_id, ip=ip
        )
        raise UnauthorizedError(INVALID_SESSION)

    if row.expires_at <= now:
        raise UnauthorizedError(INVALID_SESSION)

    user = db.get(User, row.user_id)
    if user is None or not user.is_active:
        raise UnauthorizedError(INVALID_SESSION)

    # Rotation : l'ancien jeton est révoqué et remplacé par un nouveau
    new_jwt, new_jti, new_expires_at = create_refresh_token(user.id)
    row.revoked_at = now
    row.replaced_by_jti = new_jti
    db.add(
        RefreshToken(
            jti=new_jti,
            user_id=user.id,
            expires_at=new_expires_at,
            user_agent=(user_agent or "")[:200] or None,
            ip=ip,
        )
    )
    db.commit()
    _set_refresh_cookie(response, new_jwt, new_expires_at)
    return create_access_token(user.id, user.token_version)


def revoke_presented_token(db: Session, presented_token: str) -> None:
    """Déconnexion : révoque le jeton présenté (silencieux s'il est invalide ou inconnu)."""
    data = decode_token(presented_token, REFRESH_TOKEN)
    if data is None or not data.jti:
        return
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.jti == data.jti, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=utcnow())
    )
    db.commit()


def revoke_all_sessions(db: Session, user: User) -> None:
    """
    Déconnecte l'utilisateur PARTOUT : révoque tous ses jetons de rafraîchissement et incrémente
    token_version, ce qui invalide aussi ses jetons d'accès encore en circulation.
    """
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=utcnow())
    )
    user.token_version += 1
    db.commit()


def purge_old_tokens(db: Session) -> None:
    """Supprime les jetons expirés depuis plus de 30 jours (la table ne doit pas grossir indéfiniment)."""
    db.execute(
        delete(RefreshToken).where(
            RefreshToken.expires_at < utcnow() - timedelta(days=30)
        )
    )
    db.commit()
