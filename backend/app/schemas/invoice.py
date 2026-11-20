from datetime import date, datetime

from pydantic import BaseModel, ConfigDict

from app.core.constants import InvoiceStatus
from app.schemas.common import DecimalNumber


class InvoiceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    subscription_id: int
    phone_number: str  # propriété du modèle Invoice
    invoice_number: str
    period_month: date
    amount_mad: DecimalNumber
    status: str
    due_date: date
    paid_at: datetime | None
    is_simulated: bool


class InvoiceStatusUpdate(BaseModel):
    status: InvoiceStatus
