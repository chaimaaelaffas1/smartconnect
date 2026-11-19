"""
Point d'entrée de l'API SmartConnect.
"""

import os

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Charge les variables du fichier backend/.env dans l'environnement du processus.
# load_dotenv() remonte les dossiers à partir de ce fichier jusqu'à trouver ".env".
load_dotenv()

# Création de l'application. Ces informations apparaissent dans la doc Swagger (/docs).
app = FastAPI(
    title="SmartConnect API",
    description="API de gestion et d'assistance client pour les télécommunications.",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

# --- CORS ---
# Le navigateur bloque par défaut les appels d'un site (localhost:5173)
# vers un autre (localhost:8000). On autorise explicitement le front-end.


origins = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173"
    ).split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)



@app.get("/health", tags=["Système"])
def health_check() -> dict:
    """Route de vérification : répond si l'API est en vie."""
    return {"status": "ok", "service": "SmartConnect API"}
