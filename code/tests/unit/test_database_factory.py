import pytest

from src.db.factory import create_database_client
from src.db.sqlite_client import SqliteClient
from src.db.postgres_client import PostgresClient


def test_factory_selects_sqlite(monkeypatch, tmp_path):
    """Select SQLite when DATABASE_URL specifies SQLite."""

    # Arrange
    db_path = tmp_path / "factory_test.db"
    database_url = f"sqlite:///{db_path}"

    monkeypatch.setenv("DATABASE_URL", database_url)

    # Act
    client = create_database_client()

    try:
        # Assert
        assert isinstance(client, SqliteClient)
        assert client.database_url == database_url
    finally:
        client.close()


def test_factory_selects_postgres(monkeypatch):
    """Select PostgreSQL without opening a real connection."""

    # Arrange
    database_url = (
        "postgresql+psycopg://" "test_user:test_password@localhost:5432/test_db"
    )

    monkeypatch.setenv("DATABASE_URL", database_url)

    # Act
    client = create_database_client()

    try:
        # Assert
        assert isinstance(client, PostgresClient)
        assert client.database_url == database_url
    finally:
        client.close()


def test_factory_rejects_unsupported_database(monkeypatch):
    """Reject database engines not supported by the factory."""

    # Arrange
    monkeypatch.setenv(
        "DATABASE_URL",
        "mysql+pymysql://user:password@localhost/test_db",
    )

    # Act and Assert
    with pytest.raises(ValueError, match="Unsupported database"):
        create_database_client()
