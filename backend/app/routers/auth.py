"""Routes d'authentification : inscription, connexion, rafraîchissement, profil."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.security import OAuth2PasswordRequestForm

from app.core.constants import Role
from app.core.deps import CurrentUser, DbSession
from app.core.security import (
    REFRESH_TOKEN,
    create_access_token,
    create_refresh_token,
    decode_token,
)
from app.models import User
from app.schemas.auth import RefreshRequest, Token
from app.schemas.user import ChangePasswordRequest, UserCreate, UserRead, UserUpdateMe
from app.services import user_service

router = APIRouter(prefix="/auth", tags=["Authentification"])


def _build_tokens(user: User) -> Token:
    return Token(
        access_token=create_access_token(user.id),
        refresh_token=create_refresh_token(user.id),
    )


@router.post(
    "/register", response_model=UserRead, status_code=201, summary="Inscription"
)
def register(payload: UserCreate, db: DbSession):
    """Crée un compte **client**. Le rôle ne peut pas être choisi."""
    return user_service.create_user(
        db,
        email=payload.email,
        password=payload.password,
        full_name=payload.full_name,
        phone=payload.phone,
        role=Role.CLIENT,
    )


@router.post("/login", response_model=Token, summary="Connexion")
def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], db: DbSession):
    """
    Connexion avec un **formulaire** (`username` = e-mail, `password`).
    Ce format est celui attendu par le bouton *Authorize* de Swagger.
    """
    user = user_service.authenticate(db, form.username, form.password)
    if user is None:
        # Message volontairement générique : ne révèle pas si l'e-mail existe
        raise HTTPException(
            status_code=401,
            detail="Identifiants incorrects.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Ce compte est désactivé.")
    return _build_tokens(user)


@router.post("/refresh", response_model=Token, summary="Renouveler les jetons")
def refresh(payload: RefreshRequest, db: DbSession):
    """Échange un refresh token valide contre une nouvelle paire de jetons."""
    user_id = decode_token(payload.refresh_token, REFRESH_TOKEN)
    user = db.get(User, user_id) if user_id is not None else None
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=401,
            detail="Jeton de rafraîchissement invalide ou expiré.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return _build_tokens(user)


@router.get("/me", response_model=UserRead, summary="Mon profil")
def read_me(current_user: CurrentUser):
    return current_user


@router.patch("/me", response_model=UserRead, summary="Modifier mon profil")
def update_me(payload: UserUpdateMe, current_user: CurrentUser, db: DbSession):
    return user_service.update_profile(db, current_user, payload)


@router.post("/change-password", status_code=204, summary="Changer mon mot de passe")
def change_password(
    payload: ChangePasswordRequest, current_user: CurrentUser, db: DbSession
):
    user_service.change_password(
        db, current_user, payload.current_password, payload.new_password
    )
    return Response(status_code=204)
