from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    ForeignKey,
    Integer,
    Numeric,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.subscription import Subscription


class UsageRecord(Base):
    """Consommation mensuelle d'un abonnement — SIMULÉE (is_simulated = true)."""

    __tablename__ = "usage_records"
    __table_args__ = (
        UniqueConstraint(
            "subscription_id",
            "period_month",
            name="uq_usage_records_subscription_period",
        ),
        CheckConstraint("data_used_gb >= 0", name="data_non_negative"),
        CheckConstraint("voice_used_minutes >= 0", name="voice_non_negative"),
        CheckConstraint("sms_used >= 0", name="sms_non_negative"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    subscription_id: Mapped[int] = mapped_column(
        ForeignKey("subscriptions.id", ondelete="CASCADE"), index=True
    )
    period_month: Mapped[date] = mapped_column(Date)  # toujours le 1er jour du mois
    data_used_gb: Mapped[Decimal] = mapped_column(Numeric(8, 2))
    voice_used_minutes: Mapped[int] = mapped_column(Integer)
    sms_used: Mapped[int] = mapped_column(Integer)
    is_simulated: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default=text("true")
    )

    subscription: Mapped["Subscription"] = relationship(back_populates="usage_records")
