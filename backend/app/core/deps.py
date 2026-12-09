"""Dépendances FastAPI : session de base, utilisateur courant, rôles, pagination."""

from typing import Annotated

from fastapi import Depends, Header, HTTPException, Query
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.constants import Role
from app.core.security import ACCESS_TOKEN, decode_token
from app.db.session import get_db
from app.models import User
from app.services.pagination import Pagination

from app.core.exceptions import ForbiddenError


# Indique à Swagger où se trouve la route de connexion (bouton "Authorize").
# auto_error=False : si le jeton est absent, on n'échoue pas ici, on le fait nous-mêmes
# (avec un message en français) dans get_current_user.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/v1/auth/login", auto_error=False)

# Alias pratiques : on écrit "db: DbSession" au lieu de "db: Session = Depends(get_db)"
DbSession = Annotated[Session, Depends(get_db)]


def get_current_user(
    token: Annotated[str | None, Depends(oauth2_scheme)],
    db: DbSession,
) -> User:
    """Identifie l'utilisateur à partir du jeton Bearer. Lève 401 ou 403 sinon."""
    invalid_token = HTTPException(
        status_code=401,
        detail="Jeton invalide ou expiré.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if token is None:
        raise HTTPException(
            status_code=401,
            detail="Authentification requise.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    data = decode_token(token, ACCESS_TOKEN)
    if data is None:
        raise invalid_token

    user = db.get(User, data.user_id)
    if user is None:
        raise invalid_token
    # Jeton émis avant une déconnexion globale / un changement de mot de passe : refusé immédiatement
    if data.token_version != user.token_version:
        raise invalid_token
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Ce compte est désactivé.")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_roles(*roles: Role):
    """
    Fabrique une dépendance qui n'autorise que les rôles indiqués.
    Exemple : Depends(require_roles(Role.AGENT, Role.ADMIN))
    """
    allowed = {role.value for role in roles}

    def checker(user: CurrentUser) -> User:
        if user.role not in allowed:
            raise HTTPException(
                status_code=403, detail="Accès refusé : droits insuffisants."
            )
        return user

    return checker


# Alias lisibles pour les routes
AdminUser = Annotated[User, Depends(require_roles(Role.ADMIN))]
StaffUser = Annotated[User, Depends(require_roles(Role.AGENT, Role.ADMIN))]
ClientUser = Annotated[User, Depends(require_roles(Role.CLIENT))]


def get_pagination(
    page: int = Query(1, ge=1, description="Numéro de page (à partir de 1)"),
    page_size: int = Query(10, ge=1, le=100, description="Éléments par page (1 à 100)"),
) -> Pagination:
    return Pagination(page=page, page_size=page_size)


PaginationDep = Annotated[Pagination, Depends(get_pagination)]


def require_csrf_header(
    x_csrf_protection: Annotated[str | None, Header()] = None,
) -> None:
    """
    Protection CSRF des routes qui utilisent le COOKIE (rafraîchissement, déconnexion).
    Un en-tête personnalisé ne peut pas être envoyé par un site tiers sans pré-vérification CORS,
    que notre configuration refuse pour les origines non autorisées.
    """
    if x_csrf_protection != "1":
        raise ForbiddenError("Requête refusée : en-tête de protection manquant.")
