"""
Exceptions métier. Les services les lèvent ; les gestionnaires d'erreurs (error_handlers.py)
les convertissent en réponses HTTP {"detail": "message"}.
"""


class AppError(Exception):
    """Classe de base des erreurs applicatives."""

    status_code: int = 400

    def __init__(self, detail: str, headers: dict[str, str] | None = None) -> None:
        super().__init__(detail)
        self.detail = detail
        self.headers = headers  # en-têtes HTTP supplémentaires (ex. Retry-After)


class BusinessRuleError(AppError):
    """Une règle métier n'est pas respectée (400)."""

    status_code = 400


class UnauthorizedError(AppError):
    """Authentification absente ou invalide (401)."""

    status_code = 401

    def __init__(self, detail: str = "Authentification requise.") -> None:
        super().__init__(detail, headers={"WWW-Authenticate": "Bearer"})


class ForbiddenError(AppError):
    """L'utilisateur n'a pas le droit d'effectuer cette action (403)."""

    status_code = 403


class NotFoundError(AppError):
    """Ressource introuvable ou non accessible à l'utilisateur (404)."""

    status_code = 404


class ConflictError(AppError):
    """Conflit avec l'état actuel : doublon, transition interdite... (409)."""

    status_code = 409


class TooManyRequestsError(AppError):
    """Trop de requêtes (429). `retry_after` = secondes à attendre."""

    status_code = 429

    def __init__(self, retry_after: int) -> None:
        super().__init__(
            f"Trop de requêtes. Réessayez dans {retry_after} seconde(s).",
            headers={"Retry-After": str(retry_after)},
        )
        self.retry_after = retry_after


class ServiceUnavailableError(AppError):
    """Une dépendance (moteur de recherche, modèle...) est indisponible (503)."""

    status_code = 503
