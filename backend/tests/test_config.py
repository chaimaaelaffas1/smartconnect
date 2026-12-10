import pytest
from pydantic import ValidationError

from app.core.config import Settings

BASE = {
    "database_url": "postgresql+psycopg2://u:p@localhost/db",
    "secret_key": "k" * 64,
}


def build(**overrides) -> Settings:
    # _env_file=None : ignore tout fichier .env local, seuls les arguments comptent
    return Settings(_env_file=None, **{**BASE, **overrides})


def test_weak_secret_key_is_rejected():
    with pytest.raises(ValidationError):
        build(secret_key="short")


def test_placeholder_secret_key_is_rejected():
    with pytest.raises(ValidationError):
        build(secret_key="CHANGE_ME_" + "x" * 40)


def test_wildcard_cors_is_rejected():
    with pytest.raises(ValidationError):
        build(cors_origins="*")


def test_cors_origins_are_split_and_trimmed():
    settings = build(cors_origins="http://a.test, http://b.test")
    assert settings.cors_origins_list == ["http://a.test", "http://b.test"]


def test_unsafe_production_config_refuses_to_start():
    with pytest.raises(ValidationError):
        build(app_env="production")  # cookies non sécurisés, docs ouvertes, HSTS absent...


def test_safe_production_config_is_accepted():
    settings = build(
        app_env="production",
        cookie_secure=True,
        hsts_enabled=True,
        docs_enabled=False,
        cors_origins="https://app.example.com",
    )
    assert settings.is_production
