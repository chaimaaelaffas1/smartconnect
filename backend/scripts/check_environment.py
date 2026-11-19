"""
Vérifie que l'environnement de développement SmartConnect est correctement configuré.

Utilisation (depuis le dossier backend, venv activé) :
    python scripts\\check_environment.py
"""

import importlib
import json
import os
import sys
import urllib.request

from dotenv import load_dotenv

load_dotenv()  # lit backend/.env

errors = 0  # nombre d'échecs bloquants


def ok(message: str) -> None:
    print(f"[OK]       {message}")


def warn(message: str) -> None:
    print(f"[ATTENTION] {message}")


def fail(message: str) -> None:
    global errors
    errors += 1
    print(f"[ERREUR]   {message}")


def check_python() -> None:
    """Vérifie la version de Python (3.14 utilisée pour le projet)."""
    version = sys.version_info
    label = f"{version.major}.{version.minor}.{version.micro}"

    if (version.major, version.minor) == (3, 14):
        ok(f"Python {label}")
    else:
        warn(f"Python {label} : Python 3.14 est la version utilisée pour ce projet")


def check_venv() -> None:
    """Vérifie que l'environnement virtuel est activé."""
    if sys.prefix != sys.base_prefix:
        ok("Environnement virtuel activé")
    else:
        fail("Environnement virtuel NON activé (lance .\\venv\\Scripts\\Activate.ps1)")


def check_packages() -> None:
    """Vérifie que les bibliothèques de requirements.txt sont importables."""
    modules = {
        "fastapi": "fastapi",
        "uvicorn": "uvicorn",
        "sqlalchemy": "sqlalchemy",
        "alembic": "alembic",
        "psycopg2": "psycopg2",
        "pydantic": "pydantic",
        "pydantic_settings": "pydantic-settings",
        "email_validator": "pydantic[email]",
        "dotenv": "python-dotenv",
        "multipart": "python-multipart",
        "jwt": "PyJWT",
        "bcrypt": "bcrypt",
        "pytest": "pytest",
        "httpx": "httpx",
    }
    for module_name, package_name in modules.items():
        try:
            importlib.import_module(module_name)
            ok(f"Bibliothèque {package_name}")
        except ImportError:
            fail(
                f"Bibliothèque {package_name} manquante (pip install -r requirements.txt)"
            )


def check_env_variables() -> None:
    """Vérifie la présence des variables indispensables dans .env."""
    required = ["DATABASE_URL", "SECRET_KEY", "ALGORITHM", "CORS_ORIGINS"]
    for name in required:
        value = os.getenv(name)
        if not value:
            fail(f"Variable {name} absente de backend/.env")
        elif (
            "CHANGE_ME" in value
            or "VOTRE_MOT_DE_PASSE" in value
            or "COLLE_ICI" in value
        ):
            fail(f"Variable {name} contient encore une valeur d'exemple")
        else:
            ok(f"Variable {name} définie")


def check_database() -> None:
    """Teste la connexion à PostgreSQL via SQLAlchemy."""
    from sqlalchemy import create_engine, text

    url = os.getenv("DATABASE_URL")
    if not url:
        fail("Connexion PostgreSQL impossible : DATABASE_URL manquante")
        return
    try:
        engine = create_engine(url)
        with engine.connect() as connection:
            version = connection.execute(text("SELECT version()")).scalar()
            database = connection.execute(text("SELECT current_database()")).scalar()
        ok(f"PostgreSQL connecté (base : {database})")
        print(f"           {str(version)[:60]}...")
    except Exception as error:  # noqa: BLE001 (message volontairement général pour débutant)
        fail(f"Connexion PostgreSQL échouée : {type(error).__name__}")
        print(
            "           Vérifie : service démarré, mot de passe, nom de la base, port 5432."
        )


def check_ollama() -> None:
    """Teste Ollama"""
    base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    wanted_model = os.getenv("OLLAMA_MODEL", "")
    try:
        with urllib.request.urlopen(f"{base_url}/api/tags", timeout=3) as response:
            data = json.loads(response.read().decode("utf-8"))
        models = [m.get("name", "") for m in data.get("models", [])]
        ok(f"Ollama joignable ({len(models)} modèle(s) installé(s))")
        if wanted_model and wanted_model not in models:
            warn(
                f"Le modèle '{wanted_model}' n'est pas installé (ollama pull {wanted_model})"
            )
        elif wanted_model:
            ok(f"Modèle {wanted_model} disponible")
    except Exception:  # noqa: BLE001
        warn("Ollama injoignable (lance l'application Ollama ;)")


if __name__ == "__main__":
    print("=== Vérification de l'environnement SmartConnect ===\n")
    check_python()
    check_venv()
    check_packages()
    check_env_variables()
    check_database()
    check_ollama()
    print()
    if errors == 0:
        print("Résultat : TOUT EST BON.")
        sys.exit(0)
    print(f"Résultat : {errors} problème(s) bloquant(s) à corriger.")
    sys.exit(1)
