"""Schémas liés aux utilisateurs."""

import re
from datetime import datetime
from typing import Annotated

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
    model_validator,
)

from app.core.constants import Role
from app.core.password_policy import check_password_policy


PHONE_PATTERN = r"^\+?[0-9 ]{8,20}$"

# Nom complet : espaces retirés AVANT de vérifier la longueur
FullName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=2, max_length=150)
]


def validate_password_strength(value: str) -> str:
    """Règles : 8+ caractères, une minuscule, une majuscule, un chiffre, 72 octets max."""
    if len(value) < 8:
        raise ValueError("Le mot de passe doit contenir au moins 8 caractères.")
    if len(value.encode("utf-8")) > 72:
        raise ValueError("Le mot de passe est trop long (72 octets maximum).")
    if not re.search(r"[a-z]", value):
        raise ValueError("Le mot de passe doit contenir au moins une minuscule.")
    if not re.search(r"[A-Z]", value):
        raise ValueError("Le mot de passe doit contenir au moins une majuscule.")
    if not re.search(r"[0-9]", value):
        raise ValueError("Le mot de passe doit contenir au moins un chiffre.")
    return value


PasswordStr = Annotated[str, AfterValidator(validate_password_strength)]


class UserCreate(BaseModel):
    """Inscription publique : le rôle n'est PAS modifiable par le visiteur."""

    email: EmailStr
    password: PasswordStr
    full_name: FullName
    phone: str | None = Field(default=None, pattern=PHONE_PATTERN)

    @model_validator(mode="after")
    def password_must_not_be_guessable(self) -> "UserCreate":
        """Contrôle croisé : le mot de passe ne doit pas contenir l'e-mail ni le nom."""
        check_password_policy(
            self.password, email=str(self.email), full_name=self.full_name
        )
        return self


class UserAdminCreate(UserCreate):
    """Création par un administrateur : il peut choisir le rôle."""

    role: Role = Role.CLIENT


class UserUpdateMe(BaseModel):
    """Modification de son propre profil (ni e-mail, ni rôle)."""

    full_name: FullName | None = None
    phone: str | None = Field(default=None, pattern=PHONE_PATTERN)


class UserAdminUpdate(BaseModel):
    """Modification d'un utilisateur par un administrateur."""

    full_name: FullName | None = None
    phone: str | None = Field(default=None, pattern=PHONE_PATTERN)
    role: Role | None = None
    is_active: bool | None = None


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: PasswordStr


class UserRead(BaseModel):
    """Ce que l'API renvoie : JAMAIS hashed_password."""

    model_config = ConfigDict(
        from_attributes=True
    )  # permet de lire un objet SQLAlchemy

    id: int
    # "str" et non EmailStr en sortie : on ne re-valide pas ce qui vient de notre base
    email: str
    full_name: str
    phone: str | None
    role: str
    is_active: bool
    created_at: datetime
