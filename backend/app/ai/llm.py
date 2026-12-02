"""Client du modèle de langage local (Ollama)."""

import logging
import threading
from typing import Any

import httpx

from app.core.config import settings

logger = logging.getLogger("smartconnect.llm")


class LLMUnavailableError(Exception):
    """Le modèle ne peut pas répondre : arrêté, trop lent, occupé ou mode désactivé."""


# Un seul appel au modèle à la fois : sur un PC de 8 Go, deux générations simultanées
# ralentiraient fortement la machine (et le modèle traite de toute façon les demandes une par une).
_llm_slot = threading.BoundedSemaphore(1)
SLOT_WAIT_SECONDS = 30


def generate(messages: list[dict[str, str]]) -> str:
    """
    Envoie la conversation à Ollama et retourne le texte généré.
    Lève LLMUnavailableError si le modèle ne peut pas répondre (l'appelant doit alors se replier).
    """
    if settings.llm_mode != "ollama":
        raise LLMUnavailableError("mode sans modèle activé (LLM_MODE=extractive)")

    if not _llm_slot.acquire(timeout=SLOT_WAIT_SECONDS):
        raise LLMUnavailableError("le modèle est occupé par une autre demande")

    try:
        payload = {
            "model": settings.ollama_model,
            "messages": messages,
            "stream": False,
            "keep_alive": "10m",
            "options": {"temperature": 0.2, "num_ctx": 2048, "num_predict": 300},
        }
        # connect=3 s : si Ollama est arrêté, l'échec est quasi immédiat ;
        # lecture = LLM_TIMEOUT_SECONDS : la première réponse charge le modèle en mémoire.
        timeout = httpx.Timeout(float(settings.llm_timeout_seconds), connect=3.0)
        try:
            response = httpx.post(
                f"{settings.ollama_base_url}/api/chat", json=payload, timeout=timeout
            )
            response.raise_for_status()
            content = str(response.json()["message"]["content"]).strip()
        except httpx.HTTPError as exc:  # injoignable, délai dépassé, statut 4xx/5xx...
            raise LLMUnavailableError(f"{type(exc).__name__}") from exc
        except (KeyError, TypeError, ValueError) as exc:  # réponse inattendue
            raise LLMUnavailableError("réponse d'Ollama illisible") from exc

        if not content:
            raise LLMUnavailableError("réponse vide")
        return content
    finally:
        _llm_slot.release()


def get_llm_info() -> dict[str, Any]:
    """État du modèle de langage (pour la page d'administration et /ai/status)."""
    info: dict[str, Any] = {
        "mode": settings.llm_mode,
        "model": settings.ollama_model if settings.llm_mode == "ollama" else None,
        "reachable": None,
        "model_installed": None,
    }
    if settings.llm_mode != "ollama":
        return info
    try:
        response = httpx.get(f"{settings.ollama_base_url}/api/tags", timeout=2.0)
        response.raise_for_status()
        installed = [
            str(model.get("name", "")) for model in response.json().get("models", [])
        ]
        info["reachable"] = True
        # "qwen2.5:3b" peut apparaître sous la forme "qwen2.5:3b" ou "qwen2.5:3b-instruct-q4_K_M"
        info["model_installed"] = any(
            name == settings.ollama_model or name.startswith(settings.ollama_model)
            for name in installed
        )
    except (httpx.HTTPError, ValueError):
        info["reachable"] = False
    return info
