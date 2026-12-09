from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class RefreshToken(Base):
    """
    Une session (jeton de rafraîchissement) émise pour un utilisateur.
    On ne stocke JAMAIS le jeton lui-même : seulement son identifiant unique (jti).
    """

    __tablename__ = "refresh_tokens"

    id: Mapped[int] = mapped_column(primary_key=True)
    jti: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    replaced_by_jti: Mapped[str | None] = mapped_column(
        String(32)
    )  # jeton qui l'a remplacé (rotation)
    user_agent: Mapped[str | None] = mapped_column(
        String(200)
    )  # navigateur (aide à l'audit)
    ip: Mapped[str | None] = mapped_column(String(45))  # IPv4 ou IPv6
