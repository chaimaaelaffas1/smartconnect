"""Règles métier des tickets : création, visibilité, messages, statuts, assignation."""

import uuid
from decimal import Decimal

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from app.ai.classifier import classify_text
from app.core.constants import (
    CategorySource,
    Role,
    TicketCategory,
    TicketPriority,
    TicketStatus,
)
from app.core.exceptions import (
    BusinessRuleError,
    ConflictError,
    ForbiddenError,
    NotFoundError,
)
from app.core.utils import utcnow
from app.models import Ticket, TicketMessage, TicketStatusHistory, User
from app.schemas.ticket import MessageCreate, TicketCreate
from app.services.pagination import Pagination, paginate
from app.services.priority import compute_priority

STAFF_ROLES = {Role.AGENT.value, Role.ADMIN.value}
_STAFF = {Role.AGENT.value, Role.ADMIN.value}
_EVERYONE = {Role.CLIENT.value, Role.AGENT.value, Role.ADMIN.value}

# Transitions autorisées : état actuel -> {nouvel état: rôles autorisés}
TRANSITIONS: dict[str, dict[str, set[str]]] = {
    TicketStatus.OPEN.value: {
        TicketStatus.IN_PROGRESS.value: _STAFF,
    },
    TicketStatus.IN_PROGRESS.value: {
        TicketStatus.WAITING_CUSTOMER.value: _STAFF,
        TicketStatus.RESOLVED.value: _STAFF,
    },
    TicketStatus.WAITING_CUSTOMER.value: {
        TicketStatus.IN_PROGRESS.value: _EVERYONE,
    },
    TicketStatus.RESOLVED.value: {
        TicketStatus.IN_PROGRESS.value: _EVERYONE,  # réouverture
        TicketStatus.CLOSED.value: _EVERYONE,
    },
    TicketStatus.CLOSED.value: {},  # état final
}


def is_staff(user: User) -> bool:
    return user.role in STAFF_ROLES


def _ticket_query():
    """Requête de base : charge le client et l'agent en même temps (évite le problème N+1)."""
    return select(Ticket).options(
        joinedload(Ticket.customer), joinedload(Ticket.assigned_agent)
    )


# =============================================================================
# LECTURE
# =============================================================================
def get_ticket_for_user(db: Session, ticket_id: int, user: User) -> Ticket:
    """
    Retourne le ticket s'il est visible par l'utilisateur.
    Un client qui demande le ticket d'un autre reçoit 404 (on ne révèle pas son existence).
    """
    ticket = db.scalar(_ticket_query().where(Ticket.id == ticket_id))
    if ticket is None or (not is_staff(user) and ticket.customer_id != user.id):
        raise NotFoundError("Ticket introuvable.")
    return ticket


def list_tickets(
    db: Session,
    user: User,
    pagination: Pagination,
    *,
    status: TicketStatus | None = None,
    category: TicketCategory | None = None,
    priority: TicketPriority | None = None,
    assigned_agent_id: int | None = None,
    unassigned: bool = False,
    assigned_to_me: bool = False,
    q: str | None = None,
) -> tuple[list[Ticket], int]:
    stmt = select(Ticket)

    # --- Règle de sécurité n°1 : un client ne voit que ses propres tickets ---
    if not is_staff(user):
        stmt = stmt.where(Ticket.customer_id == user.id)

    if status is not None:
        stmt = stmt.where(Ticket.status == status.value)
    if category is not None:
        stmt = stmt.where(Ticket.category == category.value)
    if priority is not None:
        stmt = stmt.where(Ticket.priority == priority.value)

    # Filtres d'assignation : réservés au personnel (ignorés pour un client)
    if is_staff(user):
        if unassigned:
            stmt = stmt.where(Ticket.assigned_agent_id.is_(None))
        elif assigned_to_me:
            stmt = stmt.where(Ticket.assigned_agent_id == user.id)
        elif assigned_agent_id is not None:
            stmt = stmt.where(Ticket.assigned_agent_id == assigned_agent_id)

    if q and q.strip():
        pattern = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(Ticket.reference.ilike(pattern), Ticket.subject.ilike(pattern))
        )

    return paginate(
        db,
        stmt,
        pagination,
        order_by=[Ticket.created_at.desc(), Ticket.id.desc()],
        options=[joinedload(Ticket.customer), joinedload(Ticket.assigned_agent)],
    )


def list_messages(db: Session, ticket: Ticket, user: User) -> list[TicketMessage]:
    stmt = (
        select(TicketMessage)
        .options(joinedload(TicketMessage.author))
        .where(TicketMessage.ticket_id == ticket.id)
        .order_by(TicketMessage.created_at, TicketMessage.id)
    )
    # --- Règle de sécurité n°2 : les notes internes sont invisibles pour un client ---
    if not is_staff(user):
        stmt = stmt.where(TicketMessage.is_internal.is_(False))
    return list(db.scalars(stmt).all())


def get_history(db: Session, ticket: Ticket) -> list[TicketStatusHistory]:
    return list(
        db.scalars(
            select(TicketStatusHistory)
            .options(joinedload(TicketStatusHistory.changed_by_user))
            .where(TicketStatusHistory.ticket_id == ticket.id)
            .order_by(TicketStatusHistory.changed_at, TicketStatusHistory.id)
        ).all()
    )


# =============================================================================
# ÉCRITURE
# =============================================================================
def create_ticket(db: Session, customer: User, data: TicketCreate) -> Ticket:
    # 1) Classification automatique + priorité (sur sujet + description)
    text = f"{data.subject}. {data.description}"
    result = classify_text(text)

    # 2) La référence dépend de l'id (donné par la base) : on met une référence
    #    temporaire unique, on flush pour obtenir l'id, puis on la remplace.
    ticket = Ticket(
        reference=f"TMP-{uuid.uuid4().hex[:12]}",
        customer_id=customer.id,
        subject=data.subject,
        description=data.description,
        category=result.category,
        category_source=CategorySource.AI.value,
        ai_confidence=Decimal(str(round(result.confidence, 3))),
        priority=compute_priority(text, result.category),
        status=TicketStatus.OPEN.value,
    )
    db.add(ticket)
    db.flush()
    ticket.reference = f"TCK-{utcnow().year}-{ticket.id:06d}"

    # 3) Premier événement de l'historique (old_status = NULL à la création)
    db.add(
        TicketStatusHistory(
            ticket_id=ticket.id,
            old_status=None,
            new_status=TicketStatus.OPEN.value,
            changed_by=customer.id,
        )
    )
    db.commit()
    db.refresh(ticket)
    return get_ticket_for_user(db, ticket.id, customer)


def _ensure_not_closed(ticket: Ticket) -> None:
    if ticket.status == TicketStatus.CLOSED.value:
        raise ConflictError("Ce ticket est clôturé : il ne peut plus être modifié.")


def _record_status_change(
    db: Session, ticket: Ticket, new_status: str, user: User
) -> None:
    """Applique un changement de statut ET l'enregistre dans l'historique (sans commit)."""
    old_status = ticket.status
    ticket.status = new_status
    ticket.updated_at = utcnow()

    if new_status == TicketStatus.RESOLVED.value:
        ticket.resolved_at = ticket.updated_at
    elif (
        new_status == TicketStatus.IN_PROGRESS.value
        and old_status == TicketStatus.RESOLVED.value
    ):
        ticket.resolved_at = None  # ticket rouvert

    db.add(
        TicketStatusHistory(
            ticket_id=ticket.id,
            old_status=old_status,
            new_status=new_status,
            changed_by=user.id,
        )
    )


def add_message(
    db: Session, ticket: Ticket, author: User, data: MessageCreate
) -> TicketMessage:
    _ensure_not_closed(ticket)

    if data.is_internal and not is_staff(author):
        raise ForbiddenError(
            "Seuls les agents et administrateurs peuvent écrire une note interne."
        )

    # Un message du client sur un ticket "en attente de sa réponse" ou "résolu"
    # relance automatiquement le traitement.
    if not is_staff(author) and ticket.status in (
        TicketStatus.WAITING_CUSTOMER.value,
        TicketStatus.RESOLVED.value,
    ):
        _record_status_change(db, ticket, TicketStatus.IN_PROGRESS.value, author)

    message = TicketMessage(
        ticket_id=ticket.id,
        author_id=author.id,
        content=data.content,
        is_internal=data.is_internal,
    )
    db.add(message)
    ticket.updated_at = utcnow()
    db.commit()
    db.refresh(message)
    return message


def change_status(
    db: Session, ticket: Ticket, user: User, new_status: TicketStatus
) -> Ticket:
    target = new_status.value
    current = ticket.status

    if target == current:
        raise BusinessRuleError("Le ticket a déjà ce statut.")

    allowed_roles = TRANSITIONS.get(current, {}).get(target)
    if allowed_roles is None:
        raise ConflictError(f"Transition interdite : {current} → {target}.")
    if user.role not in allowed_roles:
        raise ForbiddenError("Votre rôle n'autorise pas cette transition.")

    # Un agent ne touche pas aux tickets d'un collègue (un admin le peut)
    if user.role == Role.AGENT.value and ticket.assigned_agent_id not in (
        None,
        user.id,
    ):
        raise ForbiddenError("Ce ticket est assigné à un autre agent.")

    # Prise en charge : un agent qui démarre le traitement devient responsable du ticket
    if (
        current == TicketStatus.OPEN.value
        and target == TicketStatus.IN_PROGRESS.value
        and user.role == Role.AGENT.value
        and ticket.assigned_agent_id is None
    ):
        ticket.assigned_agent_id = user.id

    _record_status_change(db, ticket, target, user)
    db.commit()
    return get_ticket_for_user(db, ticket.id, user)


def assign_ticket(
    db: Session, ticket: Ticket, user: User, agent_id: int | None
) -> Ticket:
    _ensure_not_closed(ticket)

    if user.role == Role.AGENT.value:
        # Un agent peut seulement s'assigner un ticket libre (ou déjà à lui)
        if agent_id != user.id:
            raise ForbiddenError(
                "Un agent ne peut que s'assigner un ticket à lui-même."
            )
        if ticket.assigned_agent_id not in (None, user.id):
            raise ConflictError("Ce ticket est déjà assigné à un autre agent.")

    if agent_id is not None:
        target = db.get(User, agent_id)
        if target is None or not target.is_active or target.role not in STAFF_ROLES:
            raise NotFoundError("Agent introuvable.")

    ticket.assigned_agent_id = agent_id
    ticket.updated_at = utcnow()
    db.commit()
    return get_ticket_for_user(db, ticket.id, user)


def update_category(
    db: Session, ticket: Ticket, user: User, category: TicketCategory
) -> Ticket:
    """Correction manuelle d'une catégorie proposée par l'IA."""
    _ensure_not_closed(ticket)
    if category.value == ticket.category:
        raise BusinessRuleError("Le ticket a déjà cette catégorie.")
    ticket.category = category.value
    ticket.category_source = (
        CategorySource.MANUAL.value
    )  # servira à mesurer la précision de l'IA
    ticket.updated_at = utcnow()
    db.commit()
    return get_ticket_for_user(db, ticket.id, user)
