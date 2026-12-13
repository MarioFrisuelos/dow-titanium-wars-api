import os

from sqlalchemy.engine import make_url

from .base_client import BaseDatabaseClient
from .sqlite_client import SqliteClient
from .postgres_client import PostgresClient


def create_database_client() -> BaseDatabaseClient:
    database_url = os.environ.get(
        "DATABASE_URL",
        "sqlite:////data/campaign.db",
    )

    url = make_url(database_url)

    if url.get_backend_name() == "sqlite":
        return SqliteClient(database_url)

    if url.get_backend_name() == "postgresql":
        return PostgresClient(database_url)

    raise ValueError(f"Unsupported database: {url.get_backend_name()}")
