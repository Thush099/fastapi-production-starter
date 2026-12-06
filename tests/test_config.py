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


def test_postgresql_driver_is_installed():
    engine = create_engine("postgresql+psycopg://user:pass@localhost/db")
    try:
        assert engine.dialect.name == "postgresql"
        assert engine.dialect.driver == "psycopg"
    finally:
        engine.dispose()
