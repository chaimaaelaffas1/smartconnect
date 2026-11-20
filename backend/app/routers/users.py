"""Gestion des utilisateurs — réservée à l'administrateur."""

from fastapi import APIRouter, Query

from app.core.constants import Role
from app.core.deps import AdminUser, DbSession, PaginationDep
from app.schemas.common import Page
from app.schemas.user import UserAdminCreate, UserAdminUpdate, UserRead
from app.services import user_service
from app.services.pagination import page_response

router = APIRouter(prefix="/users", tags=["Utilisateurs (admin)"])


@router.get("", response_model=Page[UserRead], summary="Lister les utilisateurs")
def list_users(
    admin: AdminUser,
    db: DbSession,
    pagination: PaginationDep,
    role: Role | None = Query(None, description="Filtrer par rôle"),
    is_active: bool | None = Query(None, description="Filtrer par état du compte"),
    q: str | None = Query(None, description="Recherche dans le nom ou l'e-mail"),
):
    items, total = user_service.list_users(
        db, pagination, role=role, is_active=is_active, q=q
    )
    return page_response(items, total, pagination)


@router.post(
    "", response_model=UserRead, status_code=201, summary="Créer un utilisateur"
)
def create_user(payload: UserAdminCreate, admin: AdminUser, db: DbSession):
    return user_service.create_user(
        db,
        email=payload.email,
        password=payload.password,
        full_name=payload.full_name,
        phone=payload.phone,
        role=payload.role,
    )


@router.get("/{user_id}", response_model=UserRead, summary="Détail d'un utilisateur")
def get_user(user_id: int, admin: AdminUser, db: DbSession):
    return user_service.get_user_or_404(db, user_id)


@router.patch("/{user_id}", response_model=UserRead, summary="Modifier un utilisateur")
def update_user(
    user_id: int, payload: UserAdminUpdate, admin: AdminUser, db: DbSession
):
    user = user_service.get_user_or_404(db, user_id)
    return user_service.admin_update_user(db, user, payload, acting_admin=admin)
