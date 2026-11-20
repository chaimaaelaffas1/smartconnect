from datetime import date

from pydantic import BaseModel


class OverviewStats(BaseModel):
    total_tickets: int
    active_tickets: int  # open + in_progress + waiting_customer
    done_tickets: int  # resolved + closed
    unassigned_active_tickets: int  # tickets actifs sans agent
    avg_resolution_hours: (
        float | None
    )  # temps moyen de résolution (None s'il n'y en a pas)
    total_clients: int
    ai_corrected_tickets: int  # catégorie corrigée par un humain
    ai_accuracy_rate: (
        float | None
    )  # 1 - corrigés / total (None s'il n'y a aucun ticket)


class CountItem(BaseModel):
    key: str  # ex. "open" ou "billing"
    count: int


class DayCount(BaseModel):
    day: date
    count: int


class AgentWorkload(BaseModel):
    agent_id: int
    agent_name: str
    active_tickets: int
    done_tickets: int
