"""Production database configuration checks."""
from sqlalchemy import create_engine


def test_postgresql_driver_is_installed():
    engine = create_engine("postgresql+psycopg://user:pass@localhost/db")
    try:
        assert engine.dialect.name == "postgresql"
        assert engine.dialect.driver == "psycopg"
    finally:
        engine.dispose()
