"""Routes des tickets (réclamations)."""

from fastapi import APIRouter, Query

from app.core.constants import TicketCategory, TicketPriority, TicketStatus
from app.core.deps import ClientUser, CurrentUser, DbSession, PaginationDep, StaffUser
from app.schemas.common import Page
from app.schemas.ticket import (
    AssignRequest,
    CategoryUpdate,
    HistoryRead,
    MessageCreate,
    MessageRead,
    StatusUpdate,
    TicketCreate,
    TicketRead,
)
from app.services import ticket_service
from app.services.pagination import page_response


from fastapi import APIRouter, Depends, Query

from app.core.rate_limit import TICKET_USER_LIMITER, limit_by_user

router = APIRouter(prefix="/tickets", tags=["Tickets"])


@router.post(
    "",
    response_model=TicketRead,
    status_code=201,
    summary="Créer une réclamation",
    dependencies=[Depends(limit_by_user("tickets", TICKET_USER_LIMITER))],
)
def create_ticket(payload: TicketCreate, user: ClientUser, db: DbSession):
    """Crée un ticket. La **catégorie** et la **priorité** sont déterminées automatiquement."""
    return ticket_service.create_ticket(db, user, payload)


@router.get("", response_model=Page[TicketRead], summary="Lister les tickets")
def list_tickets(
    user: CurrentUser,
    db: DbSession,
    pagination: PaginationDep,
    # alias="status" : le paramètre d'URL s'appelle bien "status" (?status=open)
    status_filter: TicketStatus | None = Query(None, alias="status"),
    category: TicketCategory | None = Query(None),
    priority: TicketPriority | None = Query(None),
    assigned_agent_id: int | None = Query(
        None, description="Agents/admins : filtrer par agent"
    ),
    unassigned: bool = Query(False, description="Agents/admins : tickets non assignés"),
    assigned_to_me: bool = Query(False, description="Agents/admins : mes tickets"),
    q: str | None = Query(
        None, max_length=100, description="Recherche : référence ou sujet"
    ),
):
    """Un client voit **ses** tickets ; un agent ou un admin voit **tous** les tickets."""
    items, total = ticket_service.list_tickets(
        db,
        user,
        pagination,
        status=status_filter,
        category=category,
        priority=priority,
        assigned_agent_id=assigned_agent_id,
        unassigned=unassigned,
        assigned_to_me=assigned_to_me,
        q=q,
    )
    return page_response(items, total, pagination)


@router.get("/{ticket_id}", response_model=TicketRead, summary="Détail d'un ticket")
def get_ticket(ticket_id: int, user: CurrentUser, db: DbSession):
    return ticket_service.get_ticket_for_user(db, ticket_id, user)


@router.get(
    "/{ticket_id}/messages",
    response_model=list[MessageRead],
    summary="Conversation d'un ticket",
)
def list_messages(ticket_id: int, user: CurrentUser, db: DbSession):
    ticket = ticket_service.get_ticket_for_user(db, ticket_id, user)
    return ticket_service.list_messages(db, ticket, user)


@router.post(
    "/{ticket_id}/messages",
    response_model=MessageRead,
    status_code=201,
    summary="Ajouter un message",
)
def add_message(
    ticket_id: int, payload: MessageCreate, user: CurrentUser, db: DbSession
):
    ticket = ticket_service.get_ticket_for_user(db, ticket_id, user)
    return ticket_service.add_message(db, ticket, user, payload)


@router.patch(
    "/{ticket_id}/status", response_model=TicketRead, summary="Changer le statut"
)
def change_status(
    ticket_id: int, payload: StatusUpdate, user: CurrentUser, db: DbSession
):
    ticket = ticket_service.get_ticket_for_user(db, ticket_id, user)
    return ticket_service.change_status(db, ticket, user, payload.status)


@router.patch(
    "/{ticket_id}/assign", response_model=TicketRead, summary="Assigner à un agent"
)
def assign_ticket(
    ticket_id: int, payload: AssignRequest, user: StaffUser, db: DbSession
):
    ticket = ticket_service.get_ticket_for_user(db, ticket_id, user)
    return ticket_service.assign_ticket(db, ticket, user, payload.agent_id)


@router.patch(
    "/{ticket_id}/category",
    response_model=TicketRead,
    summary="Corriger la catégorie proposée par l'IA",
)
def update_category(
    ticket_id: int, payload: CategoryUpdate, user: StaffUser, db: DbSession
):
    ticket = ticket_service.get_ticket_for_user(db, ticket_id, user)
    return ticket_service.update_category(db, ticket, user, payload.category)


@router.get(
    "/{ticket_id}/history",
    response_model=list[HistoryRead],
    summary="Historique des statuts",
)
def get_history(ticket_id: int, user: CurrentUser, db: DbSession):
    ticket = ticket_service.get_ticket_for_user(db, ticket_id, user)
    return ticket_service.get_history(db, ticket)
