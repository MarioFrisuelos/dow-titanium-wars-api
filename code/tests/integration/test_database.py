import pytest

from sqlalchemy import text


def test_database_connection(db_client):
    """Verify the database accepts SQL queries."""

    # Act
    with db_client.session() as session:
        version = session.scalar(text("SELECT sqlite_version()"))

    # Assert
    assert isinstance(version, str)
    assert len(version) > 0


def test_database_file_created(db_client):
    """Verify SQLite creates the expected database file."""

    # Arrange
    from pathlib import Path

    db_path = db_client.engine.url.database

    # Assert
    assert db_path is not None
    assert Path(db_path).is_file()


def test_database_commit(db_client):
    """Verify successful transactions persist changes."""

    # Arrange and Act
    with db_client.session() as session:
        session.execute(
            text(
                "INSERT INTO campaign (uuid, name, created_at) "
                "VALUES (:uuid, :name, :created_at)"
            ),
            {
                "uuid": "12345678123456781234567812345678",
                "name": "Imperial Crusade",
                "created_at": "2026-11-25 10:00:00",
            },
        )

    # Assert using a separate session
    with db_client.session() as session:
        name = session.scalar(
            text("SELECT name FROM campaign " "WHERE name = :name"),
            {"name": "Imperial Crusade"},
        )

    assert name == "Imperial Crusade"


def test_database_rollback(db_client):
    """Verify an exception rolls back inserted data."""

    # Arrange
    campaign_name = "Failed Campaign"

    # Act
    with pytest.raises(ValueError, match="Simulated failure"):
        with db_client.session() as session:
            session.execute(
                text(
                    "INSERT INTO campaign "
                    "(uuid, name, created_at) "
                    "VALUES (:uuid, :name, :created_at)"
                ),
                {
                    "uuid": "87654321876543218765432187654321",
                    "name": campaign_name,
                    "created_at": "2026-11-25 10:00:00",
                },
            )

            raise ValueError("Simulated failure")

    # Assert
    with db_client.session() as session:
        count = session.scalar(
            text("SELECT COUNT(*) FROM campaign " "WHERE name = :name"),
            {"name": campaign_name},
        )

    assert count == 0


def test_session_transaction_cleanup(db_client):
    """Verify no active transaction remains after the session."""

    # Act
    with db_client.session() as session:
        session.execute(text("SELECT 1"))

    # Assert
    assert not session.in_transaction()
