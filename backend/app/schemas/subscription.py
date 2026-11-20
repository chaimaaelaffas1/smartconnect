from datetime import date

from pydantic import BaseModel, ConfigDict, Field

from app.core.constants import SubscriptionStatus
from app.schemas.plan import PlanRead

PHONE_PATTERN = r"^\+?[0-9 ]{8,20}$"


class SubscriptionCreate(BaseModel):
    user_id: int
    plan_id: int
    phone_number: str = Field(pattern=PHONE_PATTERN)
    start_date: date | None = None  # par défaut : aujourd'hui


class SubscriptionUpdate(BaseModel):
    status: SubscriptionStatus | None = None
    plan_id: int | None = None
    end_date: date | None = None


class SubscriptionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    plan: PlanRead  # le forfait est imbriqué : le front n'a pas besoin d'un 2e appel
    phone_number: str
    status: str
    start_date: date
    end_date: date | None
