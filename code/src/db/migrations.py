"""Bring a database schema up to date with the models.

The schema is built with Base.metadata.create_all, which creates missing
tables but never changes existing ones. upgrade_schema() runs create_all
and then adds, to tables that already existed, the columns and indexes
that were added to their models later.

It is safe to run more than once, on a fresh or an existing database.
"""

from sqlalchemy import inspect, text
from sqlalchemy.engine import Connection, Engine

from src.models import Base

# Columns added to existing tables after they were first created.
# (table, column, SQL type and constraints for ALTER TABLE ... ADD COLUMN)
ADDED_COLUMNS = [
    (
        "mission_participant",
        "player_id",
        "INTEGER REFERENCES player (id) ON DELETE RESTRICT",
    ),
    (
        "match_record",
        "player_id",
        "INTEGER REFERENCES player (id) ON DELETE RESTRICT",
    ),
]

# Indexes on those columns. create_all only adds indexes to new tables.
ADDED_INDEXES = [
    "CREATE INDEX IF NOT EXISTS ix_mission_participant_player_id "
    "ON mission_participant (player_id)",
    "CREATE UNIQUE INDEX IF NOT EXISTS uq_mission_participant_player "
    "ON mission_participant (mission_id, player_id)",
    "CREATE INDEX IF NOT EXISTS ix_match_record_player_id "
    "ON match_record (player_id)",
]


def _column_names(connection: Connection, table: str) -> set[str]:
    return {column["name"] for column in inspect(connection).get_columns(table)}


def upgrade_schema(engine: Engine) -> list[str]:
    """Create missing tables, columns and indexes in one transaction.

    Returns the "table.column" names that were added, so callers can
    report what changed. An empty list means the schema was current.
    """

    added = []

    with engine.begin() as connection:
        Base.metadata.create_all(bind=connection)

        for table, column, definition in ADDED_COLUMNS:
            if column in _column_names(connection, table):
                continue

            connection.execute(
                text(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")
            )
            added.append(f"{table}.{column}")

        for statement in ADDED_INDEXES:
            connection.execute(text(statement))

    return added
