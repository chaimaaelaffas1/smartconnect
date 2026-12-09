"""Politique de mots de passe : refuse les mots de passe courants ou liés à l'identité de l'utilisateur."""

import re

# Échantillon de mots de passe très courants (en minuscules). En production on utiliserait une
# liste de plusieurs milliers d'entrées (ex. top 10 000) ou un service de mots de passe compromis.
COMMON_PASSWORDS = frozenset(
    {
        "password",
        "password1",
        "password123",
        "passw0rd",
        "motdepasse",
        "motdepasse1",
        "motdepasse123",
        "azerty",
        "azerty123",
        "azerty1234",
        "azertyuiop",
        "qwerty",
        "qwerty123",
        "qwerty1234",
        "123456",
        "1234567",
        "12345678",
        "123456789",
        "1234567890",
        "123456a",
        "111111",
        "000000",
        "abc123",
        "abcd1234",
        "iloveyou",
        "admin",
        "admin123",
        "admin1234",
        "administrateur",
        "bonjour",
        "bonjour123",
        "bienvenue",
        "welcome",
        "welcome1",
        "letmein",
        "dragon",
        "football",
        "soleil",
        "doudou",
        "maroc",
        "maroc123",
        "marrakech",
        "casablanca",
        "smartconnect",
        "smartconnect1",
        "orange",
        "orange123",
        "changeme",
        "changeme1",
        "test1234",
        "motdepasse123456",
    }
)


def check_password_policy(
    password: str, *, email: str | None = None, full_name: str | None = None
) -> None:
    """Lève ValueError (message en français) si le mot de passe est trop prévisible."""
    lowered = password.lower()

    if lowered in COMMON_PASSWORDS:
        raise ValueError(
            "Ce mot de passe est trop courant : choisissez-en un moins prévisible."
        )

    if email:
        local_part = email.split("@", 1)[0].lower()
        if len(local_part) >= 4 and local_part in lowered:
            raise ValueError(
                "Le mot de passe ne doit pas contenir votre adresse e-mail."
            )

    if full_name:
        for token in re.split(r"\W+", full_name.lower()):
            if len(token) >= 4 and token in lowered:
                raise ValueError("Le mot de passe ne doit pas contenir votre nom.")
