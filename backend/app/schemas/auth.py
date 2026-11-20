from pydantic import BaseModel


class Token(BaseModel):
    """Réponse de /auth/login et /auth/refresh."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    refresh_token: str
