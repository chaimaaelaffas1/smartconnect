"""Statistiques du dashboard — réservées à l'administrateur."""

from fastapi import APIRouter, Query

from app.core.deps import AdminUser, DbSession
from app.schemas.stats import AgentWorkload, CountItem, DayCount, OverviewStats
from app.services import stats_service

router = APIRouter(prefix="/stats", tags=["Statistiques (admin)"])


@router.get("/overview", response_model=OverviewStats, summary="Indicateurs globaux")
def overview(admin: AdminUser, db: DbSession):
    return stats_service.get_overview(db)


@router.get(
    "/tickets-by-status", response_model=list[CountItem], summary="Tickets par statut"
)
def tickets_by_status(admin: AdminUser, db: DbSession):
    return stats_service.tickets_by_status(db)


@router.get(
    "/tickets-by-category",
    response_model=list[CountItem],
    summary="Tickets par catégorie",
)
def tickets_by_category(admin: AdminUser, db: DbSession):
    return stats_service.tickets_by_category(db)


@router.get(
    "/tickets-per-day", response_model=list[DayCount], summary="Tickets créés par jour"
)
def tickets_per_day(
    admin: AdminUser,
    db: DbSession,
    days: int = Query(30, ge=7, le=90, description="Nombre de jours (7 à 90)"),
):
    return stats_service.tickets_per_day(db, days)


@router.get(
    "/agents-workload",
    response_model=list[AgentWorkload],
    summary="Charge de travail par agent",
)
def agents_workload(admin: AdminUser, db: DbSession):
    return stats_service.agents_workload(db)
