"""Production database and settings checks."""

import pytest
from pydantic import ValidationError
from sqlalchemy import create_engine

from app.config import Settings


def test_missing_secret_key_is_rejected(monkeypatch):
    monkeypatch.delenv("SECRET_KEY", raising=False)
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_default_secret_key_is_rejected():
    with pytest.raises(ValidationError):
        Settings(secret_key="change-me-in-production")


def test_short_secret_key_is_rejected():
    with pytest.raises(ValidationError):
        Settings(secret_key="a" * 31)


def test_secret_key_errors_do_not_echo_the_value():
    value = "too-short-secret-value"
    with pytest.raises(ValidationError) as exc_info:
        Settings(secret_key=value)
    assert value not in str(exc_info.value)


def test_long_secret_key_is_accepted():
    assert Settings(secret_key="a" * 32).secret_key == "a" * 32


@pytest.mark.parametrize("minutes", [0, -1])
def test_non_positive_token_lifetime_is_rejected(minutes):
    with pytest.raises(ValidationError):
        Settings(secret_key="a" * 32, access_token_expire_minutes=minutes)


def test_default_token_lifetime_is_positive():
    assert Settings(secret_key="a" * 32).access_token_expire_minutes == 30


def test_postgresql_driver_is_installed():
    engine = create_engine("postgresql+psycopg://user:pass@localhost/db")
    try:
        assert engine.dialect.name == "postgresql"
        assert engine.dialect.driver == "psycopg"
    finally:
        engine.dispose()


@pytest.mark.parametrize(
    "url",
    [
        "postgres://user:pass@db.example:5432/app",
        "postgresql://user:pass@db.example:5432/app",
        "postgresql+psycopg://user:pass@db.example:5432/app",
    ],
)
def test_postgres_urls_use_the_installed_driver(url):
    # Heroku/Render/Railway hand out `postgres://`; a bare `postgresql://` makes
    # SQLAlchemy look for psycopg2, which requirements.txt does not install.
    from app.db import normalize_database_url

    engine = create_engine(normalize_database_url(url))
    try:
        assert engine.dialect.name == "postgresql"
        assert engine.dialect.driver == "psycopg"
    finally:
        engine.dispose()


def test_non_postgres_urls_are_left_alone():
    from app.db import normalize_database_url

    for url in ("sqlite:///./app.db", "mysql+pymysql://u:p@localhost/db", ""):
        assert normalize_database_url(url) == url
