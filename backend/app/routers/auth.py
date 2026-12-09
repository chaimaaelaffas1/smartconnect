"""Routes d'authentification : inscription, connexion, sessions, profil."""

from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, Request, Response
from fastapi.security import OAuth2PasswordRequestForm

from app.core.config import settings
from app.core.constants import Role
from app.core.deps import CurrentUser, DbSession, require_csrf_header
from app.core.exceptions import ForbiddenError, TooManyRequestsError, UnauthorizedError
from app.core.rate_limit import (
    LOGIN_FAILURE_LIMITER,
    LOGIN_IP_LIMITER,
    REFRESH_IP_LIMITER,
    REGISTER_IP_LIMITER,
    client_ip,
    limit_by_ip,
)
from app.core.security_log import fingerprint, security_log
from app.schemas.auth import AccessToken
from app.schemas.user import ChangePasswordRequest, UserCreate, UserRead, UserUpdateMe
from app.services import session_service, user_service

router = APIRouter(prefix="/auth", tags=["Authentification"])

# Le cookie de rafraîchissement : nom configurable, alias utilisé par FastAPI pour le lire
RefreshCookie = Annotated[str | None, Cookie(alias=settings.refresh_cookie_name)]


@router.post(
    "/register",
    response_model=UserRead,
    status_code=201,
    summary="Inscription",
    dependencies=[Depends(limit_by_ip("register", REGISTER_IP_LIMITER))],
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


@router.post(
    "/login",
    response_model=AccessToken,
    summary="Connexion",
    dependencies=[Depends(limit_by_ip("login", LOGIN_IP_LIMITER))],
)
def login(
    request: Request,
    response: Response,
    form: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: DbSession,
):
    """
    Connexion avec un **formulaire** (`username` = e-mail, `password`).
    Renvoie le jeton d'accès dans le corps ; le jeton de rafraîchissement est posé dans un cookie HttpOnly.
    """
    ip = client_ip(request)
    email = user_service.normalize_email(form.username)
    failure_key = f"{ip}|{email}"  # verrouillage par COUPLE (IP, e-mail) : on ne peut pas bloquer la victime

    if settings.rate_limit_enabled:
        retry_after = LOGIN_FAILURE_LIMITER.blocked_for(failure_key)
        if retry_after:
            security_log(
                "login_blocked",
                level="warning",
                ip=ip,
                email=fingerprint(email),
                retry_after=retry_after,
            )
            raise TooManyRequestsError(retry_after)

    user = user_service.authenticate(db, email, form.password)
    if user is None:
        LOGIN_FAILURE_LIMITER.record(failure_key)
        security_log("login_failed", level="warning", ip=ip, email=fingerprint(email))
        raise UnauthorizedError(
            "Identifiants incorrects."
        )  # message volontairement générique

    if not user.is_active:
        security_log("login_inactive_account", level="warning", user_id=user.id, ip=ip)
        raise ForbiddenError("Ce compte est désactivé.")

    LOGIN_FAILURE_LIMITER.reset(failure_key)
    access_token = session_service.issue_session(
        db, user, response, ip=ip, user_agent=request.headers.get("user-agent")
    )
    security_log("login_success", user_id=user.id, ip=ip)
    return AccessToken(access_token=access_token)


@router.post(
    "/refresh",
    response_model=AccessToken,
    summary="Renouveler la session (cookie)",
    dependencies=[
        Depends(limit_by_ip("refresh", REFRESH_IP_LIMITER)),
        Depends(require_csrf_header),
    ],
)
def refresh(
    request: Request,
    response: Response,
    db: DbSession,
    refresh_cookie: RefreshCookie = None,
):
    """Échange le cookie de rafraîchissement contre un nouveau jeton d'accès (et un nouveau cookie)."""
    if refresh_cookie is None:
        raise UnauthorizedError("Session absente ou expirée.")
    access_token = session_service.rotate_session(
        db,
        refresh_cookie,
        response,
        ip=client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    return AccessToken(access_token=access_token)


@router.post(
    "/logout",
    status_code=204,
    summary="Déconnexion de cet appareil",
    dependencies=[Depends(require_csrf_header)],
)
def logout(response: Response, db: DbSession, refresh_cookie: RefreshCookie = None):
    """Révoque la session courante et supprime le cookie. Toujours 204 (idempotent)."""
    if refresh_cookie:
        session_service.revoke_presented_token(db, refresh_cookie)
    session_service.clear_refresh_cookie(response)
    security_log("logout")


@router.post(
    "/logout-all", status_code=204, summary="Déconnexion de tous les appareils"
)
def logout_all(response: Response, current_user: CurrentUser, db: DbSession):
    """Révoque **toutes** les sessions de l'utilisateur (jetons de rafraîchissement ET jetons d'accès)."""
    session_service.revoke_all_sessions(db, current_user)
    session_service.clear_refresh_cookie(response)
    security_log("logout_all", user_id=current_user.id)


@router.get("/me", response_model=UserRead, summary="Mon profil")
def read_me(current_user: CurrentUser):
    return current_user


@router.patch("/me", response_model=UserRead, summary="Modifier mon profil")
def update_me(payload: UserUpdateMe, current_user: CurrentUser, db: DbSession):
    return user_service.update_profile(db, current_user, payload)


@router.post("/change-password", status_code=204, summary="Changer mon mot de passe")
def change_password(
    payload: ChangePasswordRequest,
    response: Response,
    current_user: CurrentUser,
    db: DbSession,
):
    """Change le mot de passe et **déconnecte tous les appareils** (l'utilisateur doit se reconnecter)."""
    user_service.change_password(
        db, current_user, payload.current_password, payload.new_password
    )
    session_service.clear_refresh_cookie(response)
