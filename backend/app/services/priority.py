"""Priorité initiale d'un ticket, par règles."""

from app.ai.classifier import contains_keyword, normalize_text
from app.core.constants import TicketCategory, TicketPriority

URGENT_KEYWORDS = [
    "coupure totale",
    "aucun service",
    "plus de service",
    "urgent",
    "fraude",
    "piratage",
    "usurpation",
    "vol de",
]
HIGH_KEYWORDS = [
    "impossible",
    "bloque",
    "double factur",
    "depuis plusieurs jours",
    "toujours pas",
    "inadmissible",
]

# Catégories "courantes" : priorité moyenne par défaut
MEDIUM_CATEGORIES = {
    TicketCategory.BILLING.value,
    TicketCategory.PLAN_OFFER.value,
    TicketCategory.MOBILE_NETWORK.value,
    TicketCategory.INTERNET_FIBER.value,
    TicketCategory.SIM_ACTIVATION.value,
}


def compute_priority(text: str, category: str) -> str:
    normalized = normalize_text(text)
    if any(contains_keyword(normalized, kw) for kw in URGENT_KEYWORDS):
        return TicketPriority.URGENT.value
    if any(contains_keyword(normalized, kw) for kw in HIGH_KEYWORDS):
        return TicketPriority.HIGH.value
    if category in MEDIUM_CATEGORIES:
        return TicketPriority.MEDIUM.value
    return TicketPriority.LOW.value
