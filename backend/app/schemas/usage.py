from datetime import date

from pydantic import BaseModel

from app.schemas.common import DecimalNumber


class UsageSummary(BaseModel):
    """Consommation du mois courant d'une ligne, comparée à ce qu'inclut le forfait."""

    subscription_id: int
    phone_number: str
    plan_name: str
    period_month: date
    data_used_gb: DecimalNumber
    data_included_gb: DecimalNumber
    voice_used_minutes: int
    voice_included_minutes: int
    sms_used: int
    sms_included: int
    is_simulated: bool


class UsageHistoryItem(BaseModel):
    """Une ligne de l'historique mensuel (pour les graphiques)."""

    subscription_id: int
    phone_number: str
    period_month: date
    data_used_gb: DecimalNumber
    voice_used_minutes: int
    sms_used: int
    is_simulated: bool
