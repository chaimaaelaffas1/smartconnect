"""
Classification des réclamations.

⚠ VERSION PROVISOIRE : règles à base de mots-clés.
l'intérieur de classify_text() sera remplacé par un modèle
scikit-learn (TF-IDF + régression logistique) ; la SIGNATURE ne changera pas.
"""

import re
import unicodedata
from dataclasses import dataclass

from app.core.constants import TicketCategory


@dataclass(frozen=True)
class ClassificationResult:
    category: str  # une valeur de TicketCategory
    confidence: float  # entre 0 et 1


# Mots-clés SANS accents, en minuscules. Un mot-clé de 4 lettres ou moins doit correspondre
# à un mot entier ("sim" ne doit pas se déclencher sur "simple") ; les autres sont des
# préfixes ("factur" couvre facture, facturation, facturé...).
KEYWORDS: dict[str, list[str]] = {
    TicketCategory.BILLING.value: [
        "factur",
        "montant",
        "prelev",
        "paiement",
        "payer",
        "rembours",
        "tarif",
        "debite",
        "frais",
        "tva",
        "solde",
        "recharge",
    ],
    TicketCategory.MOBILE_NETWORK.value: [
        "reseau",
        "signal",
        "couverture",
        "appel",
        "coupure",
        "antenne",
        "4g",
        "5g",
        "3g",
        "sms",
        "communication",
        "mobile",
    ],
    TicketCategory.INTERNET_FIBER.value: [
        "fibre",
        "internet",
        "wifi",
        "box",
        "routeur",
        "modem",
        "debit",
        "connexion",
        "adsl",
        "ping",
        "latence",
        "technicien",
    ],
    TicketCategory.PLAN_OFFER.value: [
        "forfait",
        "offre",
        "option",
        "promotion",
        "promo",
        "abonnement",
        "resili",
        "upgrade",
        "changer de",
        "migration",
        "engagement",
    ],
    TicketCategory.SIM_ACTIVATION.value: [
        "sim",
        "puk",
        "pin",
        "activ",
        "esim",
        "portabilite",
        "numero",
        "carte sim",
        "nouvelle ligne",
    ],
    TicketCategory.CUSTOMER_SERVICE.value: [
        "service client",
        "conseiller",
        "agent",
        "attente",
        "boutique",
        "accueil",
        "personnel",
        "insatisf",
        "reclamation",
        "plainte",
        "impoli",
        "aucune reponse",
        "pas de reponse",
        "rappel",
    ],
}


def normalize_text(text: str) -> str:
    """Minuscules, sans accents, espaces normalisés. 'Facturé  ÉLEVÉE' -> 'facture elevee'."""
    decomposed = unicodedata.normalize("NFD", text.lower())
    without_accents = "".join(c for c in decomposed if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", without_accents).strip()


def contains_keyword(normalized_text: str, keyword: str) -> bool:
    """Vrai si le mot-clé apparaît au début d'un mot (ou comme mot entier s'il est court)."""
    pattern = rf"\b{re.escape(keyword)}"
    if len(keyword) <= 4:
        pattern += r"\b"
    return re.search(pattern, normalized_text) is not None


def classify_text(text: str) -> ClassificationResult:
    """Retourne la catégorie la plus probable et une confiance estimée."""
    normalized = normalize_text(text)
    scores = {
        category: sum(
            1 for keyword in keywords if contains_keyword(normalized, keyword)
        )
        for category, keywords in KEYWORDS.items()
    }

    best_category = max(scores, key=lambda category: scores[category])
    best_score = scores[best_category]
    if best_score == 0:
        return ClassificationResult(TicketCategory.OTHER.value, 0.30)

    total = sum(scores.values())
    # Plus la catégorie gagnante domine et plus elle a de mots-clés, plus la confiance est élevée.
    confidence = 0.5 + 0.45 * (best_score / total) * min(1.0, best_score / 2)
    return ClassificationResult(best_category, round(min(confidence, 0.95), 3))
