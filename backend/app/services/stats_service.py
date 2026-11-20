"""Calculs statistiques pour le dashboard administrateur."""

from collections import defaultdict
from datetime import date, timedelta

from sqlalchemy import Date, cast, extract, func, select
from sqlalchemy.orm import Session

from app.core.constants import CategorySource, Role, TicketCategory, TicketStatus
from app.models import Ticket, User
from app.schemas.stats import AgentWorkload, CountItem, DayCount, OverviewStats

ACTIVE_STATUSES = [
    TicketStatus.OPEN.value,
    TicketStatus.IN_PROGRESS.value,
    TicketStatus.WAITING_CUSTOMER.value,
]
DONE_STATUSES = [TicketStatus.RESOLVED.value, TicketStatus.CLOSED.value]


def _count_tickets(db: Session, *conditions) -> int:
    return db.scalar(select(func.count(Ticket.id)).where(*conditions)) or 0


def get_overview(db: Session) -> OverviewStats:
    total = _count_tickets(db)
    active = _count_tickets(db, Ticket.status.in_(ACTIVE_STATUSES))
    done = _count_tickets(db, Ticket.status.in_(DONE_STATUSES))
    unassigned = _count_tickets(
        db, Ticket.status.in_(ACTIVE_STATUSES), Ticket.assigned_agent_id.is_(None)
    )

    # Temps moyen de résolution : moyenne de (resolved_at - created_at), en secondes, puis en heures
    avg_seconds = db.scalar(
        select(
            func.avg(extract("epoch", Ticket.resolved_at - Ticket.created_at))
        ).where(Ticket.resolved_at.is_not(None))
    )
    avg_hours = round(float(avg_seconds) / 3600, 1) if avg_seconds is not None else None

    clients = (
        db.scalar(select(func.count(User.id)).where(User.role == Role.CLIENT.value))
        or 0
    )

    corrected = _count_tickets(
        db, Ticket.category_source == CategorySource.MANUAL.value
    )
    accuracy = round(1 - corrected / total, 3) if total else None

    return OverviewStats(
        total_tickets=total,
        active_tickets=active,
        done_tickets=done,
        unassigned_active_tickets=unassigned,
        avg_resolution_hours=avg_hours,
        total_clients=clients,
        ai_corrected_tickets=corrected,
        ai_accuracy_rate=accuracy,
    )


def tickets_by_status(db: Session) -> list[CountItem]:
    rows = dict(
        db.execute(
            select(Ticket.status, func.count(Ticket.id)).group_by(Ticket.status)
        ).all()
    )
    # On renvoie TOUS les statuts, même ceux à 0 : le graphique garde la même forme
    return [CountItem(key=s.value, count=rows.get(s.value, 0)) for s in TicketStatus]


def tickets_by_category(db: Session) -> list[CountItem]:
    rows = dict(
        db.execute(
            select(Ticket.category, func.count(Ticket.id)).group_by(Ticket.category)
        ).all()
    )
    return [CountItem(key=c.value, count=rows.get(c.value, 0)) for c in TicketCategory]


def tickets_per_day(db: Session, days: int = 30) -> list[DayCount]:
    today = date.today()
    start = today - timedelta(days=days - 1)
    day_column = cast(Ticket.created_at, Date)

    rows = dict(
        db.execute(
            select(day_column, func.count(Ticket.id))
            .where(day_column >= start)
            .group_by(day_column)
        ).all()
    )
    # Les jours sans ticket n'apparaissent pas dans la requête : on les complète avec 0
    return [
        DayCount(
            day=start + timedelta(days=offset),
            count=rows.get(start + timedelta(days=offset), 0),
        )
        for offset in range(days)
    ]


def agents_workload(db: Session) -> list[AgentWorkload]:
    agents = db.scalars(
        select(User)
        .where(User.role == Role.AGENT.value, User.is_active.is_(True))
        .order_by(User.full_name)
    ).all()

    rows = db.execute(
        select(Ticket.assigned_agent_id, Ticket.status, func.count(Ticket.id))
        .where(Ticket.assigned_agent_id.is_not(None))
        .group_by(Ticket.assigned_agent_id, Ticket.status)
    ).all()

    active: dict[int, int] = defaultdict(int)
    done: dict[int, int] = defaultdict(int)
    for agent_id, status, count in rows:
        if status in ACTIVE_STATUSES:
            active[agent_id] += count
        else:
            done[agent_id] += count

    return [
        AgentWorkload(
            agent_id=agent.id,
            agent_name=agent.full_name,
            active_tickets=active[agent.id],
            done_tickets=done[agent.id],
        )
        for agent in agents
    ]
