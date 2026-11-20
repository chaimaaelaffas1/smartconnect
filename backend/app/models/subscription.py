from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, Date, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import SubscriptionStatus, sql_in
from app.db.base import Base

if TYPE_CHECKING:
    from app.models.invoice import Invoice
    from app.models.plan import Plan
    from app.models.usage_record import UsageRecord
    from app.models.user import User


class Subscription(Base):
    """Abonnement : un client possède un forfait associé à un numéro (fictif)."""

    __tablename__ = "subscriptions"
    __table_args__ = (
        CheckConstraint(
            f"status IN ({sql_in(SubscriptionStatus)})", name="status_valid"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    plan_id: Mapped[int] = mapped_column(ForeignKey("plans.id"), index=True)
    phone_number: Mapped[str] = mapped_column(String(20), unique=True)
    status: Mapped[str] = mapped_column(
        String(20),
        default=SubscriptionStatus.ACTIVE.value,
        server_default=SubscriptionStatus.ACTIVE.value,
    )
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date)

    user: Mapped["User"] = relationship(back_populates="subscriptions")
    plan: Mapped["Plan"] = relationship(back_populates="subscriptions")
    usage_records: Mapped[list["UsageRecord"]] = relationship(
        back_populates="subscription", cascade="all, delete-orphan"
    )
    invoices: Mapped[list["Invoice"]] = relationship(
        back_populates="subscription", cascade="all, delete-orphan"
    )
