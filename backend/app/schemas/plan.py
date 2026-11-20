from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.schemas.common import DecimalNumber

PlanName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=2, max_length=100)
]


class PlanCreate(BaseModel):
    name: PlanName
    description: str | None = Field(default=None, max_length=1000)
    # Les bornes correspondent aux capacités des colonnes Numeric(8,2) et Numeric(6,2)
    monthly_price_mad: Decimal = Field(ge=0, le=999999, decimal_places=2)
    data_gb: Decimal = Field(ge=0, le=9999, decimal_places=2)
    voice_minutes: int = Field(ge=0, le=1_000_000)
    sms_count: int = Field(ge=0, le=1_000_000)


class PlanUpdate(BaseModel):
    """Tous les champs sont facultatifs : on ne modifie que ce qui est envoyé."""

    name: PlanName | None = None
    description: str | None = Field(default=None, max_length=1000)
    monthly_price_mad: Decimal | None = Field(
        default=None, ge=0, le=999999, decimal_places=2
    )
    data_gb: Decimal | None = Field(default=None, ge=0, le=9999, decimal_places=2)
    voice_minutes: int | None = Field(default=None, ge=0, le=1_000_000)
    sms_count: int | None = Field(default=None, ge=0, le=1_000_000)
    is_active: bool | None = None


class PlanRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str | None
    monthly_price_mad: DecimalNumber
    data_gb: DecimalNumber
    voice_minutes: int
    sms_count: int
    is_active: bool
