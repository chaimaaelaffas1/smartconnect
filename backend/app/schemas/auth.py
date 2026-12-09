from pydantic import BaseModel


class AccessToken(BaseModel):
    """Réponse de /auth/login et /auth/refresh. Le jeton de rafraîchissement est dans un COOKIE HttpOnly."""

    access_token: str
    token_type: str = "bearer"
