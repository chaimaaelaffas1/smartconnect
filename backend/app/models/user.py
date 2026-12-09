from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, CheckConstraint, DateTime, String, func, text, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import Role, sql_in
from app.db.base import Base

if (
    TYPE_CHECKING
):  # imports utilisés seulement pour l'éditeur (évite les imports circulaires)
    from app.models.subscription import Subscription
    from app.models.ticket import Ticket


class User(Base):
    """Utilisateur de la plateforme : client, agent ou administrateur."""

    __tablename__ = "users"
    __table_args__ = (CheckConstraint(f"role IN ({sql_in(Role)})", name="role_valid"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255))
    full_name: Mapped[str] = mapped_column(String(150))
    phone: Mapped[str | None] = mapped_column(String(20))
    role: Mapped[str] = mapped_column(
        String(20), default=Role.CLIENT.value, server_default=Role.CLIENT.value
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default=text("true")
    )
    # Version de session : l'incrémenter invalide TOUS les jetons d'accès déjà émis pour cet utilisateur
    token_version: Mapped[int] = mapped_column(
        Integer, default=0, server_default=text("0")
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relations
    subscriptions: Mapped[list["Subscription"]] = relationship(back_populates="user")
    tickets: Mapped[list["Ticket"]] = relationship(
        back_populates="customer", foreign_keys="Ticket.customer_id"
    )
    assigned_tickets: Mapped[list["Ticket"]] = relationship(
        back_populates="assigned_agent", foreign_keys="Ticket.assigned_agent_id"
    )

    def __repr__(self) -> str:
        return f"<User id={self.id} email={self.email!r} role={self.role}>"
