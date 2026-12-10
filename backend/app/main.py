"""Point d'entrée de l'API SmartConnect."""
import logging
import time
import uuid

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import settings
from app.core.deps import DbSession
from app.core.error_handlers import cors_headers, register_exception_handlers
from app.core.logging_config import setup_logging
from app.core.rate_limit import GLOBAL_IP_LIMITER, client_ip
from app.core.security_headers import security_headers_for
from app.core.security_log import security_log
from app.routers.api import api_router

setup_logging()
logger = logging.getLogger("smartconnect")

# En production, la documentation interactive n'est pas exposée (carte de l'API offerte aux attaquants)
app = FastAPI(
    title=settings.app_name,
    description=(
        "API de gestion et d'assistance client pour les télécommunications (projet PFE).\n\n"
        "**Données de consommation et de factures : SIMULÉES.**"
    ),
    version=settings.app_version,
    docs_url="/docs" if settings.docs_enabled else None,
    redoc_url="/redoc" if settings.docs_enabled else None,
    openapi_url="/openapi.json" if settings.docs_enabled else None,
)

# --- CORS strict : origines exactes, méthodes et en-têtes EXPLICITES ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,  # nécessaire au cookie de rafraîchissement
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-CSRF-Protection"],
    expose_headers=["X-Request-ID", "Retry-After"],
    max_age=600,  # le navigateur mémorise la pré-vérification CORS 10 minutes
)


def _early_rejection(request: Request, path: str) -> JSONResponse | None:
    """Refus AVANT toute route : corps trop volumineux, ou trop de requêtes depuis une même adresse."""
    # 1) Taille annoncée du corps (un client malveillant peut mentir ou utiliser le mode « chunked » :
    #    la limite sur chaque champ Pydantic reste la protection de fond)
    length = request.headers.get("content-length")
    if length and length.isdigit() and int(length) > settings.max_request_body_bytes:
        security_log("request_too_large", level="warning", ip=client_ip(request), path=path, size=length)
        return JSONResponse(
            status_code=413, content={"detail": "Requête trop volumineuse."}, headers=cors_headers(request)
        )

    # 2) Limite globale par IP (hors pré-vérifications CORS)
    if path.startswith("/api/") and request.method != "OPTIONS" and settings.rate_limit_enabled:
        retry_after = GLOBAL_IP_LIMITER.hit(f"global:{client_ip(request)}")
        if retry_after:
            security_log("rate_limited", level="warning", limit="global", key=client_ip(request), retry_after=retry_after)
            return JSONResponse(
                status_code=429,
                content={"detail": f"Trop de requêtes. Réessayez dans {retry_after} seconde(s)."},
                headers={"Retry-After": str(retry_after), **cors_headers(request)},
            )
    return None


# --- Identifiant de requête, protections précoces, en-têtes de sécurité, journal d'accès ---
@app.middleware("http")
async def request_context(request: Request, call_next):
    request_id = uuid.uuid4().hex[:12]
    request.state.request_id = request_id  # disponible dans les gestionnaires d'erreurs
    started = time.perf_counter()
    path = request.url.path

    response = _early_rejection(request, path) or await call_next(request)

    duration_ms = (time.perf_counter() - started) * 1000
    response.headers["X-Request-ID"] = request_id
    for name, value in security_headers_for(path).items():
        response.headers.setdefault(name, value)
    # On journalise le CHEMIN seulement (pas les paramètres d'URL), jamais le corps de la requête
    logger.info(
        "%s %s -> %s (%.0f ms) [%s]",
        request.method, path, response.status_code, duration_ms, request_id,
    )
    return response


# --- Gestionnaires d'erreurs globaux (voir app/core/error_handlers.py) ---
register_exception_handlers(app)

# --- Routes métier ---
app.include_router(api_router)


# --- Routes de santé ---
@app.get("/health", tags=["Système"])
def health_check() -> dict:
    """Liveness : l'API répond (ne teste PAS la base de données)."""
    return {"status": "ok", "service": settings.app_name}


@app.get("/health/ready", tags=["Système"])
def readiness_check(db: DbSession) -> dict:
    """Readiness : l'API peut-elle réellement travailler ? Teste la connexion à PostgreSQL."""
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError:
        logger.exception("Contrôle de santé : base de données injoignable")
        raise HTTPException(status_code=503, detail="Base de données indisponible.")
    return {"status": "ready", "database": "ok"}
