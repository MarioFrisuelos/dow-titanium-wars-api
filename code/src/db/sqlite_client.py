from sqlalchemy import event
from .base_client import BaseDatabaseClient


class SqliteClient(BaseDatabaseClient):
    """SQLite-specific database configuration."""

    def __init__(
        self,
        database_url: str = "sqlite:////data/campaign.db",
    ) -> None:
        super().__init__(database_url)

        if self.engine.dialect.name != "sqlite":
            self.close()
            raise ValueError("SqliteClient requires a SQLite URL")

        @event.listens_for(self.engine, "connect")
        def enable_foreign_keys(dbapi_connection, connection_record):
            cursor = dbapi_connection.cursor()

            try:
                cursor.execute("PRAGMA foreign_keys=ON")
            finally:
                cursor.close()
