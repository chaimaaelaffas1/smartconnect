from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Numeric,
    String,
    Text,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import (
    CategorySource,
    TicketCategory,
    TicketPriority,
    TicketStatus,
    sql_in,
)
from app.db.base import Base

if TYPE_CHECKING:
    from app.models.user import User


class Ticket(Base):
    """Réclamation d'un client."""

    __tablename__ = "tickets"
    __table_args__ = (
        CheckConstraint(
            f"category IN ({sql_in(TicketCategory)})", name="category_valid"
        ),
        CheckConstraint(
            f"category_source IN ({sql_in(CategorySource)})",
            name="category_source_valid",
        ),
        CheckConstraint(
            f"priority IN ({sql_in(TicketPriority)})", name="priority_valid"
        ),
        CheckConstraint(f"status IN ({sql_in(TicketStatus)})", name="status_valid"),
        CheckConstraint(
            "ai_confidence IS NULL OR (ai_confidence >= 0 AND ai_confidence <= 1)",
            name="confidence_range",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    reference: Mapped[str] = mapped_column(
        String(20), unique=True
    )  # ex. TCK-2027-000012
    customer_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    assigned_agent_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"), index=True
    )
    subject: Mapped[str] = mapped_column(String(150))
    description: Mapped[str] = mapped_column(Text)
    category: Mapped[str] = mapped_column(String(30), index=True)
    category_source: Mapped[str] = mapped_column(
        String(10), default=CategorySource.AI.value
    )
    ai_confidence: Mapped[Decimal | None] = mapped_column(Numeric(4, 3))
    priority: Mapped[str] = mapped_column(String(10))
    status: Mapped[str] = mapped_column(
        String(20), default=TicketStatus.OPEN.value, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    customer: Mapped["User"] = relationship(
        back_populates="tickets", foreign_keys="Ticket.customer_id"
    )
    assigned_agent: Mapped["User | None"] = relationship(
        back_populates="assigned_tickets", foreign_keys="Ticket.assigned_agent_id"
    )
    messages: Mapped[list["TicketMessage"]] = relationship(
        back_populates="ticket",
        cascade="all, delete-orphan",
        order_by="TicketMessage.created_at",
    )
    status_history: Mapped[list["TicketStatusHistory"]] = relationship(
        back_populates="ticket",
        cascade="all, delete-orphan",
        order_by="TicketStatusHistory.changed_at",
    )

    @property
    def customer_name(self) -> str:
        return self.customer.full_name

    @property
    def assigned_agent_name(self) -> str | None:
        return self.assigned_agent.full_name if self.assigned_agent else None


class TicketMessage(Base):
    """Message d'une conversation de ticket (peut être une note interne)."""

    __tablename__ = "ticket_messages"

    id: Mapped[int] = mapped_column(primary_key=True)
    ticket_id: Mapped[int] = mapped_column(
        ForeignKey("tickets.id", ondelete="CASCADE"), index=True
    )
    author_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    content: Mapped[str] = mapped_column(Text)
    is_internal: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default=text("false")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    ticket: Mapped["Ticket"] = relationship(back_populates="messages")
    author: Mapped["User"] = relationship()

    @property
    def author_name(self) -> str:
        return self.author.full_name

    @property
    def author_role(self) -> str:
        return self.author.role


class TicketStatusHistory(Base):
    """Historique : qui a changé le statut, quand, de quoi vers quoi."""

    __tablename__ = "ticket_status_history"

    id: Mapped[int] = mapped_column(primary_key=True)
    ticket_id: Mapped[int] = mapped_column(
        ForeignKey("tickets.id", ondelete="CASCADE"), index=True
    )
    old_status: Mapped[str | None] = mapped_column(String(20))  # NULL à la création
    new_status: Mapped[str] = mapped_column(String(20))
    changed_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    changed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    ticket: Mapped["Ticket"] = relationship(back_populates="status_history")
    changed_by_user: Mapped["User"] = relationship(
        foreign_keys="TicketStatusHistory.changed_by"
    )

    @property
    def changed_by_name(self) -> str:
        return self.changed_by_user.full_name
