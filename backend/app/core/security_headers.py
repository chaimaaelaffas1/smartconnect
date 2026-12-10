"""En-têtes de sécurité ajoutés à toutes les réponses."""
from app.core.config import settings

# Pour toutes les réponses
BASE_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "geolocation=(), microphone=(), camera=(), payment=()",
    "Cross-Origin-Opener-Policy": "same-origin",
}

# Pour les réponses de l'API (JSON uniquement) : rien ne doit être chargé ni mis en cache
API_HEADERS = {
    "Cache-Control": "no-store",
    "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'",
}


def security_headers_for(path: str) -> dict[str, str]:
    """En-têtes à ajouter pour un chemin donné. /docs (Swagger) ne reçoit pas le CSP strict de l'API."""
    headers = dict(BASE_HEADERS)
    if path.startswith("/api/") or path.startswith("/health"):
        headers.update(API_HEADERS)
    if settings.hsts_enabled:
        headers["Strict-Transport-Security"] = "max-age=63072000; includeSubDomains"
    return headers
