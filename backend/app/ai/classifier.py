"""
Classification des réclamations.

Deux moteurs, avec la MÊME interface  classify_text(texte) -> ClassificationResult :
  1. "ml"    : modèle scikit-learn entraîné (ai_training/train_classifier.py)
  2. "rules" : règles à mots-clés, utilisées en REPLI si le modèle est absent ou illisible
"""

import json
import logging
import re
import threading
import unicodedata
from dataclasses import dataclass
from typing import Any

import joblib

from app.core.config import settings
from app.core.constants import TicketCategory
import hashlib
import hmac
from app.core.security_log import security_log

logger = logging.getLogger("smartconnect.classifier")

# En dessous de ce seuil, l'interface affiche « à vérifier »
REVIEW_THRESHOLD = 0.60


@dataclass(frozen=True)
class ClassificationResult:
    category: str  # une valeur de TicketCategory
    confidence: float  # entre 0 et 1
    engine: str = "rules"  # "ml" ou "rules"
    needs_review: bool = False  # confiance faible : un humain devrait vérifier


# =============================================================================
# Moteur 2 : règles à mots-clés (repli)
# =============================================================================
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


def classify_with_rules(text: str) -> ClassificationResult:
    """Moteur à règles : catégorie ayant le plus de mots-clés dans le texte."""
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
        return ClassificationResult(TicketCategory.OTHER.value, 0.30, "rules", True)

    total = sum(scores.values())
    confidence = round(
        min(0.5 + 0.45 * (best_score / total) * min(1.0, best_score / 2), 0.95), 3
    )
    return ClassificationResult(
        best_category, confidence, "rules", confidence < REVIEW_THRESHOLD
    )


# =============================================================================
# Moteur 1 : modèle de machine learning
# =============================================================================
_model_lock = threading.Lock()
_model: Any = None
_load_attempted = False


def _expected_model_hash() -> str | None:
    """Empreinte SHA-256 attendue, enregistrée à l'entraînement dans classifier.meta.json."""
    try:
        meta = json.loads(settings.classifier_meta_file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    value = meta.get("model_sha256")
    return str(value) if value else None


def _load_model() -> Any:
    """Charge le modèle UNE fois (au premier appel), après vérification de son intégrité."""
    global _model, _load_attempted
    with _model_lock:
        if _load_attempted:
            return _model
        _load_attempted = True

        path = settings.classifier_file
        if not path.exists():
            logger.warning(
                "Modèle absent (%s) : repli sur les règles. "
                "Pour l'entraîner : python -m ai_training.train_classifier",
                path,
            )
            return None

        # --- Intégrité : vérifiée AVANT de désérialiser (joblib/pickle peut exécuter du code) ---
        expected = _expected_model_hash()
        if expected is None:
            logger.warning(
                "Aucune empreinte attendue pour le modèle : intégrité NON vérifiée. Ré-entraîne-le."
            )
        else:
            actual = hashlib.sha256(path.read_bytes()).hexdigest()
            if not hmac.compare_digest(expected, actual):
                security_log("model_integrity_failure", level="error", file=path.name)
                logger.error(
                    "Empreinte du modèle incorrecte (fichier altéré ?) : repli sur les règles."
                )
                return None

        try:
            model = joblib.load(path)
            unknown = {str(c) for c in model.classes_} - {
                c.value for c in TicketCategory
            }
            if unknown:
                raise ValueError(
                    f"catégories inconnues dans le modèle : {sorted(unknown)}"
                )
            _model = model
            logger.info("Classifieur ML chargé : %s", path.name)
        except Exception:  # noqa: BLE001 — fichier corrompu, version incompatible, etc.
            logger.exception("Impossible de charger le modèle : repli sur les règles")
            _model = None
        return _model


def reload_classifier() -> None:
    """Oublie le modèle en mémoire : il sera rechargé au prochain appel (après un ré-entraînement)."""
    global _model, _load_attempted
    with _model_lock:
        _model = None
        _load_attempted = False


def classify_text(text: str) -> ClassificationResult:
    """
    Retourne la catégorie la plus probable et la confiance du moteur.
    Interface STABLE : c'est la seule fonction utilisée par le reste de l'application.
    """
    model = _load_model()
    if model is None:
        return classify_with_rules(text)

    try:
        probabilities = model.predict_proba([text])[0]
    except Exception:  # noqa: BLE001
        logger.exception("Erreur de prédiction : repli sur les règles")
        return classify_with_rules(text)

    best_index = int(probabilities.argmax())
    confidence = float(probabilities[best_index])
    category = str(model.classes_[best_index])

    # Confiance trop faible : on préfère "other" à une catégorie douteuse
    if confidence < settings.classifier_confidence_threshold:
        category = TicketCategory.OTHER.value

    return ClassificationResult(
        category=category,
        confidence=round(confidence, 3),
        engine="ml",
        needs_review=confidence < REVIEW_THRESHOLD,
    )


def get_classifier_info() -> dict[str, Any]:
    """Informations sur le moteur actif (pour la page d'administration et /ai/status)."""
    model = _load_model()
    info: dict[str, Any] = {
        "engine": "ml" if model is not None else "rules",
        "confidence_threshold": settings.classifier_confidence_threshold,
        "review_threshold": REVIEW_THRESHOLD,
    }
    meta_path = settings.classifier_meta_file
    if model is not None and meta_path.exists():
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            info.update(
                {
                    "model_name": meta.get("model_name"),
                    "trained_at": meta.get("trained_at"),
                    "metrics": meta.get("metrics"),
                    "disclaimer": meta.get("disclaimer"),
                }
            )
        except (OSError, ValueError):
            logger.warning("Métadonnées du classifieur illisibles : %s", meta_path)
    return info
