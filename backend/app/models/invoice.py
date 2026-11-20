from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Numeric,
    String,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import InvoiceStatus, sql_in
from app.db.base import Base

if TYPE_CHECKING:
    from app.models.subscription import Subscription


class Invoice(Base):
    """Facture mensuelle — SIMULÉE. Aucun paiement réel n'existe dans SmartConnect."""

    __tablename__ = "invoices"
    __table_args__ = (
        CheckConstraint("amount_mad >= 0", name="amount_non_negative"),
        CheckConstraint(f"status IN ({sql_in(InvoiceStatus)})", name="status_valid"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    subscription_id: Mapped[int] = mapped_column(
        ForeignKey("subscriptions.id", ondelete="CASCADE"), index=True
    )
    invoice_number: Mapped[str] = mapped_column(String(30), unique=True)
    period_month: Mapped[date] = mapped_column(Date)
    # Montant figé à l'émission (copié, pas recalculé à partir du forfait)
    amount_mad: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    status: Mapped[str] = mapped_column(
        String(20),
        default=InvoiceStatus.PENDING.value,
        server_default=InvoiceStatus.PENDING.value,
    )
    due_date: Mapped[date] = mapped_column(Date)
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    is_simulated: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default=text("true")
    )

    subscription: Mapped["Subscription"] = relationship(back_populates="invoices")

    @property
    def phone_number(self) -> str:
        """Numéro de l'abonnement facturé (pratique pour l'affichage)."""
        return self.subscription.phone_number
