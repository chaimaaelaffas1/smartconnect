"""Point d'entrée de l'API SmartConnect."""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.exceptions import AppError
from app.routers.api import api_router

app = FastAPI(
    title=settings.app_name,
    description=(
        "API de gestion et d'assistance client pour les télécommunications.\n\n"
        "**Données de consommation et de factures : SIMULÉES.**"
    ),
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
)


# --- Conversion des exceptions métier en réponses HTTP {"detail": "..."} ---
@app.exception_handler(AppError)
async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})


# --- Routes ---
app.include_router(api_router)


@app.get("/health", tags=["Système"])
def health_check() -> dict:
    """Route de vérification : répond si l'API est en vie."""
    return {"status": "ok", "service": settings.app_name}
