"""Forfaits (offres fictives)."""

from fastapi import APIRouter, Query

from app.core.constants import Role
from app.core.deps import AdminUser, CurrentUser, DbSession
from app.schemas.plan import PlanCreate, PlanRead, PlanUpdate
from app.services import billing_service

router = APIRouter(prefix="/plans", tags=["Forfaits"])


@router.get("", response_model=list[PlanRead], summary="Lister les forfaits")
def list_plans(
    user: CurrentUser,
    db: DbSession,
    include_inactive: bool = Query(
        False, description="Inclure les forfaits retirés (admin)"
    ),
):
    # Seul un admin peut voir les forfaits inactifs ; pour les autres le paramètre est ignoré
    show_inactive = include_inactive and user.role == Role.ADMIN.value
    return billing_service.list_plans(db, include_inactive=show_inactive)


@router.post("", response_model=PlanRead, status_code=201, summary="Créer un forfait")
def create_plan(payload: PlanCreate, admin: AdminUser, db: DbSession):
    return billing_service.create_plan(db, payload)


@router.patch("/{plan_id}", response_model=PlanRead, summary="Modifier un forfait")
def update_plan(plan_id: int, payload: PlanUpdate, admin: AdminUser, db: DbSession):
    plan = billing_service.get_plan_or_404(db, plan_id)
    return billing_service.update_plan(db, plan, payload)
