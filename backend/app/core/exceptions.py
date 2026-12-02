"""
Exceptions métier. Les services les lèvent ; main.py les convertit en réponses HTTP.
Toutes produisent le format JSON {"detail": "message"}.
"""


class AppError(Exception):
    """Classe de base des erreurs applicatives."""

    status_code: int = 400

    def __init__(self, detail: str) -> None:
        super().__init__(detail)
        self.detail = detail


class BusinessRuleError(AppError):
    """Une règle métier n'est pas respectée (400)."""

    status_code = 400


class ForbiddenError(AppError):
    """L'utilisateur n'a pas le droit d'effectuer cette action (403)."""

    status_code = 403


class NotFoundError(AppError):
    """Ressource introuvable ou non accessible à l'utilisateur (404)."""

    status_code = 404


class ConflictError(AppError):
    """Conflit avec l'état actuel : doublon, transition interdite... (409)."""

    status_code = 409


class ServiceUnavailableError(AppError):
    """Une dépendance (moteur de recherche, modèle...) est indisponible (503)."""

    status_code = 503
