"""
Importe tous les modèles : indispensable pour qu'Alembic (et SQLAlchemy)
connaissent toutes les tables via Base.metadata.
"""

from app.models.chat import ChatMessage, ChatSession
from app.models.invoice import Invoice
from app.models.kb_document import KbDocument
from app.models.plan import Plan
from app.models.subscription import Subscription
from app.models.ticket import Ticket, TicketMessage, TicketStatusHistory
from app.models.usage_record import UsageRecord
from app.models.user import User
from app.models.refresh_token import RefreshToken


__all__ = [
    "ChatMessage",
    "ChatSession",
    "Invoice",
    "KbDocument",
    "Plan",
    "Subscription",
    "Ticket",
    "TicketMessage",
    "TicketStatusHistory",
    "UsageRecord",
    "User",
    "RefreshToken",
]
