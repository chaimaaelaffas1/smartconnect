"""Consommation (SIMULÉE) du client connecté."""

from fastapi import APIRouter, Query

from app.core.deps import ClientUser, DbSession
from app.schemas.usage import UsageHistoryItem, UsageSummary
from app.services import billing_service

router = APIRouter(prefix="/usage", tags=["Consommation (simulée)"])


@router.get(
    "/me", response_model=list[UsageSummary], summary="Consommation du mois courant"
)
def my_usage(user: ClientUser, db: DbSession):
    return billing_service.get_current_usage(db, user)


@router.get(
    "/me/history",
    response_model=list[UsageHistoryItem],
    summary="Historique de consommation",
)
def my_usage_history(
    user: ClientUser,
    db: DbSession,
    months: int = Query(6, ge=1, le=12, description="Nombre de mois (1 à 12)"),
):
    return billing_service.get_usage_history(db, user, months)
