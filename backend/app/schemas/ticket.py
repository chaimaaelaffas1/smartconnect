"""Schémas des tickets, messages et historique."""

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints

from app.core.constants import TicketCategory, TicketStatus
from app.schemas.common import DecimalNumber

TicketSubject = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=5, max_length=150)
]
TicketDescription = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=20, max_length=3000)
]
MessageContent = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=3000)
]


class TicketCreate(BaseModel):
    subject: TicketSubject
    description: TicketDescription


class TicketRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    reference: str
    customer_id: int
    customer_name: str  # propriété du modèle Ticket
    assigned_agent_id: int | None
    assigned_agent_name: str | None  # propriété du modèle Ticket
    subject: str
    description: str
    category: str
    category_source: str  # "ai" ou "manual"
    ai_confidence: DecimalNumber | None
    priority: str
    status: str
    created_at: datetime
    updated_at: datetime
    resolved_at: datetime | None


class MessageCreate(BaseModel):
    content: MessageContent
    is_internal: bool = False  # note interne : réservée aux agents/admins


class MessageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ticket_id: int
    author_id: int
    author_name: str
    author_role: str
    content: str
    is_internal: bool
    created_at: datetime


class StatusUpdate(BaseModel):
    status: TicketStatus


class AssignRequest(BaseModel):
    agent_id: int | None  # null = retirer l'assignation (admin uniquement)


class CategoryUpdate(BaseModel):
    category: TicketCategory


class HistoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    old_status: str | None
    new_status: str
    changed_by: int
    changed_by_name: str
    changed_at: datetime
