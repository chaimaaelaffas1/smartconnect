from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, CheckConstraint, Integer, Numeric, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.subscription import Subscription


class Plan(Base):
    """Forfait (offre) — données FICTIVES, non liées à un opérateur réel."""

    __tablename__ = "plans"
    __table_args__ = (
        CheckConstraint("monthly_price_mad >= 0", name="price_non_negative"),
        CheckConstraint("data_gb >= 0", name="data_non_negative"),
        CheckConstraint("voice_minutes >= 0", name="voice_non_negative"),
        CheckConstraint("sms_count >= 0", name="sms_non_negative"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    description: Mapped[str | None] = mapped_column(Text)
    # Numeric = décimal EXACT (indispensable pour l'argent ; jamais de float)
    monthly_price_mad: Mapped[Decimal] = mapped_column(Numeric(8, 2))
    data_gb: Mapped[Decimal] = mapped_column(Numeric(6, 2))
    voice_minutes: Mapped[int] = mapped_column(Integer)
    sms_count: Mapped[int] = mapped_column(Integer)
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default=text("true")
    )

    subscriptions: Mapped[list["Subscription"]] = relationship(back_populates="plan")
