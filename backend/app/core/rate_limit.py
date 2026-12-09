"""
Limitation de débit EN MÉMOIRE (fenêtre glissante).

⚠ Limite assumée : l'état est propre à CE processus. Avec plusieurs processus ou serveurs il faudrait
un stockage partagé (ex. Redis). Parfait pour un projet de démonstration mono-processus.
"""

import math
import threading
import time
from collections import deque
from collections.abc import Callable

from fastapi import Depends, Request

from app.core.config import settings
from app.core.deps import CurrentUser
from app.core.exceptions import TooManyRequestsError
from app.core.security_log import security_log


class SlidingWindowLimiter:
    """Autorise au plus `max_events` événements par clé pendant `window_seconds`."""

    def __init__(
        self,
        max_events: int,
        window_seconds: float,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.max_events = max_events
        self.window = window_seconds
        self._clock = clock  # injectable : permet de tester sans attendre
        self._events: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    # --- méthodes internes (le verrou est déjà pris par l'appelant) ---
    def _active(self, key: str, now: float) -> deque[float]:
        events = self._events.setdefault(key, deque())
        while (
            events and now - events[0] >= self.window
        ):  # oublie les événements trop anciens
            events.popleft()
        return events

    def _retry_after(self, events: deque[float], now: float) -> int:
        if len(events) < self.max_events:
            return 0
        return max(1, math.ceil(self.window - (now - events[0])))

    def _sweep(self, now: float) -> None:
        """Évite que le dictionnaire grossisse indéfiniment (nettoyage occasionnel)."""
        if len(self._events) > 10_000:
            for key in [
                k
                for k, ev in self._events.items()
                if not ev or now - ev[-1] >= self.window
            ]:
                del self._events[key]

    # --- API publique ---
    def blocked_for(self, key: str) -> int:
        """Secondes restantes avant déblocage (0 = pas bloqué). N'enregistre rien."""
        with self._lock:
            now = self._clock()
            return self._retry_after(self._active(key, now), now)

    def record(self, key: str) -> None:
        """Enregistre un événement (ex. un échec de connexion)."""
        with self._lock:
            now = self._clock()
            self._active(key, now).append(now)
            self._sweep(now)

    def hit(self, key: str) -> int:
        """Vérifie PUIS enregistre : retourne 0 si autorisé, sinon les secondes à attendre."""
        with self._lock:
            now = self._clock()
            events = self._active(key, now)
            retry_after = self._retry_after(events, now)
            if retry_after:
                return retry_after
            events.append(now)
            self._sweep(now)
            return 0

    def reset(self, key: str) -> None:
        with self._lock:
            self._events.pop(key, None)

    def clear(self) -> None:
        with self._lock:
            self._events.clear()


def client_ip(request: Request) -> str:
    """
    Adresse IP du client. L'en-tête X-Forwarded-For est FALSIFIABLE : on ne le lit que si
    TRUST_PROXY_HEADERS=true (c'est-à-dire derrière un proxy de confiance qui le réécrit).
    """
    if settings.trust_proxy_headers:
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "inconnue"


# ----------------------------------------------------------------------------
# Limiteurs de l'application
# ----------------------------------------------------------------------------
LOGIN_FAILURE_LIMITER = SlidingWindowLimiter(
    settings.login_max_failures, settings.login_lockout_seconds
)
LOGIN_IP_LIMITER = SlidingWindowLimiter(30, 60)
REGISTER_IP_LIMITER = SlidingWindowLimiter(settings.rate_limit_register_per_hour, 3600)
REFRESH_IP_LIMITER = SlidingWindowLimiter(60, 60)
CHAT_USER_LIMITER = SlidingWindowLimiter(settings.rate_limit_chat_per_minute, 60)
TICKET_USER_LIMITER = SlidingWindowLimiter(settings.rate_limit_ticket_per_hour, 3600)
GLOBAL_IP_LIMITER = SlidingWindowLimiter(settings.rate_limit_global_per_minute, 60)


def enforce(limiter: SlidingWindowLimiter, name: str, key: str) -> None:
    """Applique un limiteur ; lève TooManyRequestsError (429) si la limite est dépassée."""
    if not settings.rate_limit_enabled:
        return
    retry_after = limiter.hit(f"{name}:{key}")
    if retry_after:
        security_log(
            "rate_limited",
            level="warning",
            limit=name,
            key=key,
            retry_after=retry_after,
        )
        raise TooManyRequestsError(retry_after)


def limit_by_ip(name: str, limiter: SlidingWindowLimiter):
    """Dépendance FastAPI : limite par adresse IP."""

    def dependency(request: Request) -> None:
        enforce(limiter, name, client_ip(request))

    return dependency


def limit_by_user(name: str, limiter: SlidingWindowLimiter):
    """Dépendance FastAPI : limite par utilisateur connecté (identifié par son jeton)."""

    def dependency(user: CurrentUser) -> None:
        enforce(limiter, name, str(user.id))

    return dependency
