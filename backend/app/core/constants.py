"""
Valeurs autorisées dans toute l'application.
"""

from enum import StrEnum


class Role(StrEnum):
    CLIENT = "client"
    AGENT = "agent"
    ADMIN = "admin"


class TicketStatus(StrEnum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    WAITING_CUSTOMER = "waiting_customer"
    RESOLVED = "resolved"
    CLOSED = "closed"


class TicketPriority(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class TicketCategory(StrEnum):
    BILLING = "billing"
    MOBILE_NETWORK = "mobile_network"
    INTERNET_FIBER = "internet_fiber"
    PLAN_OFFER = "plan_offer"
    SIM_ACTIVATION = "sim_activation"
    CUSTOMER_SERVICE = "customer_service"
    OTHER = "other"


class CategorySource(StrEnum):
    AI = "ai"
    MANUAL = "manual"


class InvoiceStatus(StrEnum):
    PENDING = "pending"
    PAID = "paid"
    OVERDUE = "overdue"


class SubscriptionStatus(StrEnum):
    ACTIVE = "active"
    SUSPENDED = "suspended"
    TERMINATED = "terminated"


class ChatRole(StrEnum):
    USER = "user"
    ASSISTANT = "assistant"


def sql_in(enum_class: type[StrEnum]) -> str:
    """
    Transforme une énumération en liste SQL, pour les contraintes CHECK.
    Exemple : sql_in(Role) -> "'client', 'agent', 'admin'"
    """
    return ", ".join(f"'{member.value}'" for member in enum_class)
