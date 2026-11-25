"""Point d'entrée de l'API SmartConnect"""

import logging
import time
import uuid

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import settings
from app.core.deps import DbSession
from app.core.error_handlers import register_exception_handlers
from app.core.logging_config import setup_logging
from app.routers.api import api_router

setup_logging()
logger = logging.getLogger("smartconnect")

app = FastAPI(
    title=settings.app_name,
    description=("API de gestion et d'assistance client pour les télécommunications"),
    version=settings.app_version,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

# --- CORS : autorise le front-end ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=[
        "X-Request-ID"
    ],  # lisible par le JavaScript du front (aide au support)
)


# --- Identifiant de requête + journal d'accès ---
@app.middleware("http")
async def request_context(request: Request, call_next):
    request_id = uuid.uuid4().hex[:12]
    request.state.request_id = request_id  # disponible dans les gestionnaires d'erreurs
    started = time.perf_counter()

    response = await call_next(request)

    duration_ms = (time.perf_counter() - started) * 1000
    response.headers["X-Request-ID"] = request_id
    # On journalise le CHEMIN seulement (pas les paramètres d'URL), jamais le corps de la requête
    logger.info(
        "%s %s -> %s (%.0f ms) [%s]",
        request.method,
        request.url.path,
        response.status_code,
        duration_ms,
        request_id,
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
