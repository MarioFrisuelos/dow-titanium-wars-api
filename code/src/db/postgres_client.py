from .base_client import BaseDatabaseClient


class PostgresClient(BaseDatabaseClient):
    """PostgreSQL-specific database configuration."""

    def __init__(self, database_url: str) -> None:
        super().__init__(database_url)

        if self.engine.dialect.name != "postgresql":
            self.close()
            raise ValueError("PostgresClient requires a PostgreSQL URL")
