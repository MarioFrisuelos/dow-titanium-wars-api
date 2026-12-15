"""Integration tests for upgrade_schema() on old and fresh databases.

Run from code/ with:
    python -m unittest tests.integration.test_player_migration -v
"""

import tempfile
import unittest

from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError

from src.db.migrations import upgrade_schema
from src.db.sqlite_client import SqliteClient

# The schema as it was before the player domain (taken from the
# existing data/campaign.db), with only the tables the upgrade touches.
OLD_SCHEMA = [
    """CREATE TABLE campaign (
        id INTEGER NOT NULL, uuid CHAR(32) NOT NULL, name VARCHAR(150) NOT NULL,
        description TEXT, created_at DATETIME NOT NULL, start_at DATETIME,
        ends_at DATETIME, PRIMARY KEY (id), UNIQUE (uuid))""",
    """CREATE TABLE faction (
        id INTEGER NOT NULL, uuid CHAR(32) NOT NULL, name VARCHAR(100) NOT NULL,
        description TEXT, alignment VARCHAR(8) NOT NULL, PRIMARY KEY (id),
        UNIQUE (uuid), UNIQUE (name))""",
    """CREATE TABLE mission (
        id INTEGER NOT NULL, campaign_id INTEGER NOT NULL, name VARCHAR(150) NOT NULL,
        description_objective TEXT NOT NULL, sequence_number INTEGER NOT NULL,
        environment_type VARCHAR(10) NOT NULL, status VARCHAR(9) NOT NULL,
        outcome_description TEXT, PRIMARY KEY (id),
        FOREIGN KEY(campaign_id) REFERENCES campaign (id) ON DELETE CASCADE)""",
    """CREATE TABLE mission_participant (
        id INTEGER NOT NULL, mission_id INTEGER NOT NULL,
        faction_id INTEGER NOT NULL, team_number INTEGER, PRIMARY KEY (id),
        CONSTRAINT uq_mission_participant_faction UNIQUE (mission_id, faction_id),
        FOREIGN KEY(mission_id) REFERENCES mission (id) ON DELETE CASCADE,
        FOREIGN KEY(faction_id) REFERENCES faction (id) ON DELETE RESTRICT)""",
    "CREATE INDEX ix_mission_participant_faction_id "
    "ON mission_participant (faction_id)",
    """CREATE TABLE match_record (
        id INTEGER NOT NULL, participant_id INTEGER NOT NULL,
        result VARCHAR(7) NOT NULL, recorded_at DATETIME NOT NULL,
        PRIMARY KEY (id), UNIQUE (participant_id),
        FOREIGN KEY(participant_id) REFERENCES mission_participant (id)
            ON DELETE CASCADE)""",
    """CREATE TABLE leaderboard (
        id INTEGER NOT NULL, faction_id INTEGER NOT NULL,
        total_wins INTEGER NOT NULL, total_losses INTEGER NOT NULL,
        win_rate FLOAT NOT NULL, loss_rate FLOAT NOT NULL,
        last_updated DATETIME NOT NULL, PRIMARY KEY (id), UNIQUE (faction_id),
        FOREIGN KEY(faction_id) REFERENCES faction (id) ON DELETE RESTRICT)""",
]

OLD_ROWS = [
    "INSERT INTO campaign VALUES (1, 'aa', 'Kronus', NULL, '2026-01-01', NULL, NULL)",
    "INSERT INTO faction VALUES (1, 'bb', 'Orks', NULL, 'xenos')",
    "INSERT INTO faction VALUES (2, 'cc', 'Eldar', NULL, 'xenos')",
    "INSERT INTO mission VALUES (1, 1, 'Raid', 'Win', 1, 'normal', 'pending', NULL)",
    "INSERT INTO mission_participant VALUES (1, 1, 1, 1)",
    "INSERT INTO mission_participant VALUES (2, 1, 2, 2)",
    "INSERT INTO match_record VALUES (1, 1, 'victory', '2026-01-02')",
]

NEW_INDEXES = {
    "mission_participant": {
        "ix_mission_participant_player_id",
        "uq_mission_participant_player",
    },
    "match_record": {"ix_match_record_player_id"},
}


class UpgradeSchemaTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_client = SqliteClient(
            f"sqlite:///{self.temp_dir.name}/test_campaign.db"
        )

    def tearDown(self) -> None:
        self.db_client.close()
        self.temp_dir.cleanup()

    def build_old_database(self) -> None:
        with self.db_client.engine.begin() as connection:
            for statement in OLD_SCHEMA + OLD_ROWS:
                connection.execute(text(statement))

    def assertCurrentSchema(self) -> None:
        inspector = inspect(self.db_client.engine)

        self.assertIn("player", inspector.get_table_names())

        for table in ["mission_participant", "match_record"]:
            with self.subTest(table=table):
                columns = {c["name"]: c for c in inspector.get_columns(table)}

                self.assertIn("player_id", columns)
                self.assertTrue(columns["player_id"]["nullable"])

                foreign_keys = [
                    fk
                    for fk in inspector.get_foreign_keys(table)
                    if fk["constrained_columns"] == ["player_id"]
                ]
                self.assertEqual(len(foreign_keys), 1)
                self.assertEqual(foreign_keys[0]["referred_table"], "player")

                # Read ON DELETE from SQLite itself: SQLAlchemy does not
                # parse it from a column added with ALTER TABLE.
                with self.db_client.engine.connect() as connection:
                    on_delete = {
                        row[3]: row[6]
                        for row in connection.execute(
                            text(f"PRAGMA foreign_key_list({table})")
                        )
                    }
                self.assertEqual(on_delete["player_id"], "RESTRICT")

                index_names = {index["name"] for index in inspector.get_indexes(table)}
                self.assertTrue(NEW_INDEXES[table] <= index_names)

    def test_upgrade_old_database(self):
        self.build_old_database()

        added = upgrade_schema(self.db_client.engine)

        self.assertEqual(
            added, ["mission_participant.player_id", "match_record.player_id"]
        )
        self.assertCurrentSchema()

        with self.db_client.engine.connect() as connection:
            rows = connection.execute(
                text("SELECT id, faction_id, player_id FROM mission_participant")
            ).all()
            records = connection.execute(
                text("SELECT id, result, player_id FROM match_record")
            ).all()

        self.assertEqual(rows, [(1, 1, None), (2, 2, None)])
        self.assertEqual(records, [(1, "victory", None)])

    def test_upgrade_runs_twice(self):
        self.build_old_database()

        upgrade_schema(self.db_client.engine)
        added = upgrade_schema(self.db_client.engine)

        self.assertEqual(added, [])
        self.assertCurrentSchema()

    def test_upgraded_database_enforces_new_rules(self):
        self.build_old_database()
        upgrade_schema(self.db_client.engine)

        with self.db_client.engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO player (id, uuid, nickname, is_active, "
                    "created_at, updated_at) VALUES "
                    "(1, 'dd', 'Gabriel', 1, '2026-01-01', '2026-01-01')"
                )
            )
            connection.execute(
                text("UPDATE mission_participant SET player_id = 1 WHERE id = 1")
            )

        # Unknown player.
        with self.assertRaises(IntegrityError):
            with self.db_client.engine.begin() as connection:
                connection.execute(
                    text("UPDATE match_record SET player_id = 99 WHERE id = 1")
                )

        # Same player twice in one mission.
        with self.assertRaises(IntegrityError):
            with self.db_client.engine.begin() as connection:
                connection.execute(
                    text("UPDATE mission_participant SET player_id = 1 WHERE id = 2")
                )

        # A linked player cannot be removed.
        with self.assertRaises(IntegrityError):
            with self.db_client.engine.begin() as connection:
                connection.execute(text("DELETE FROM player WHERE id = 1"))

    def test_fresh_database(self):
        added = upgrade_schema(self.db_client.engine)

        self.assertEqual(added, [])
        self.assertCurrentSchema()

        tables = set(inspect(self.db_client.engine).get_table_names())

        self.assertEqual(
            tables,
            {
                "campaign",
                "faction",
                "leaderboard",
                "match_record",
                "mission",
                "mission_participant",
                "player",
            },
        )


if __name__ == "__main__":
    unittest.main()
