"""
Gestionnaires d'erreurs globaux : toutes les erreurs de l'API ont le format {"detail": ...}
et des messages en français.
"""

import logging
from http import HTTPStatus

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.config import settings
from app.core.exceptions import AppError

from app.core.security_headers import security_headers_for

logger = logging.getLogger("smartconnect")

# Messages français pour les statuts HTTP standards dont le texte par défaut est en anglais
FRENCH_HTTP_MESSAGES = {
    401: "Authentification requise.",
    403: "Accès refusé.",
    404: "Ressource introuvable.",
    405: "Méthode non autorisée.",
    429: "Trop de requêtes. Réessayez dans un instant.",
}

# Traduction des types d'erreurs de validation de Pydantic.
# {min_length}, {max_length}... sont remplacés par les valeurs du contexte de l'erreur.
VALIDATION_MESSAGES = {
    "missing": "Ce champ est obligatoire.",
    "string_type": "Un texte est attendu.",
    "string_too_short": "Texte trop court (minimum {min_length} caractères).",
    "string_too_long": "Texte trop long (maximum {max_length} caractères).",
    "string_pattern_mismatch": "Format invalide.",
    "int_type": "Un nombre entier est attendu.",
    "int_parsing": "Un nombre entier est attendu.",
    "float_type": "Un nombre est attendu.",
    "float_parsing": "Un nombre est attendu.",
    "decimal_type": "Un nombre décimal est attendu.",
    "decimal_parsing": "Un nombre décimal est attendu.",
    "decimal_max_places": "Maximum {decimal_places} décimales.",
    "bool_type": "Une valeur vrai/faux est attendue.",
    "bool_parsing": "Une valeur vrai/faux est attendue.",
    "greater_than_equal": "La valeur doit être supérieure ou égale à {ge}.",
    "less_than_equal": "La valeur doit être inférieure ou égale à {le}.",
    "greater_than": "La valeur doit être strictement supérieure à {gt}.",
    "less_than": "La valeur doit être strictement inférieure à {lt}.",
    "enum": "Valeur non autorisée (attendu : {expected}).",
    "literal_error": "Valeur non autorisée (attendu : {expected}).",
    "date_parsing": "Date invalide (format AAAA-MM-JJ).",
    "date_type": "Date invalide (format AAAA-MM-JJ).",
    "json_invalid": "Le corps de la requête n'est pas un JSON valide.",
}


def _request_id(request: Request) -> str:
    return getattr(request.state, "request_id", "inconnue")


def cors_headers(request: Request) -> dict[str, str]:
    """En-têtes CORS pour les réponses produites HORS de CORSMiddleware (erreurs 500)."""
    origin = request.headers.get("origin")
    if origin and origin in settings.cors_origins_list:
        return {
            "Access-Control-Allow-Origin": origin,
            "Access-Control-Allow-Credentials": "true",
            "Vary": "Origin",
        }
    return {}


def _translate_validation_error(error: dict) -> dict:
    """
    Transforme une erreur Pydantic en {loc, msg, type} avec un message français.
    On ne recopie volontairement PAS le champ "input" : il peut contenir un mot de passe.
    """
    error_type = str(error.get("type", ""))
    context = error.get("ctx") or {}
    message = str(error.get("msg", ""))

    if error_type == "value_error":
        # Nos validateurs personnalisés lèvent des ValueError dont le message est déjà en français
        message = message.removeprefix("Value error, ")
        if "valid email address" in message:
            message = "Adresse e-mail invalide."
    elif error_type in VALIDATION_MESSAGES:
        template = VALIDATION_MESSAGES[error_type]
        try:
            message = template.format(**context)
        except (KeyError, IndexError):
            message = template

    return {
        "loc": [str(part) for part in error.get("loc", [])],
        "msg": message,
        "type": error_type,
    }


def register_exception_handlers(app: FastAPI) -> None:
    """Branche tous les gestionnaires sur l'application."""

    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
        # Erreurs métier levées par les services (401, 403, 404, 409, 429...)
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail},
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        details = [_translate_validation_error(error) for error in exc.errors()]
        return JSONResponse(status_code=422, content={"detail": details})

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        detail = exc.detail
        # Si le message est le texte anglais par défaut ("Not Found"...), on le traduit.
        # Nos propres messages (déjà en français) sont conservés tels quels.
        try:
            default_phrase = HTTPStatus(exc.status_code).phrase
        except ValueError:
            default_phrase = ""
        if detail == default_phrase or detail == "Not authenticated":
            detail = FRENCH_HTTP_MESSAGES.get(exc.status_code, detail)
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": detail},
            headers=getattr(
                exc, "headers", None
            ),  # conserve "WWW-Authenticate" pour les 401
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        request_id = _request_id(request)
        # La trace complète va dans le JOURNAL (jamais dans la réponse)
        logger.exception(
            "Erreur non gérée [%s] %s %s", request_id, request.method, request.url.path
        )
        return JSONResponse(
            status_code=500,
            content={"detail": f"Erreur interne du serveur. Référence : {request_id}"},
                        headers={
                "X-Request-ID": request_id,
                **cors_headers(request),
                **security_headers_for(request.url.path),
            },

        )
