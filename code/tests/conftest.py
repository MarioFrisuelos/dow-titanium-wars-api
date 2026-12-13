from collections.abc import Iterator

import pytest

from src.db.sqlite_client import SqliteClient
from src.models import Base


@pytest.fixture
def db_client(tmp_path) -> Iterator[SqliteClient]:
    """Provide an isolated SQLite database with ORM tables."""

    db_path = tmp_path / "test_campaign.db"
    database_url = f"sqlite:///{db_path}"

    client = SqliteClient(database_url)

    try:
        Base.metadata.create_all(client.engine)
        yield client
    finally:
        client.close()
