"""Integration tests for the player fixtures.

Run from code/ with:
    python -m unittest tests.integration.test_player_seed -v
"""

import tempfile
import unittest

from sqlalchemy import select

from src.db.seed.faction_seed import seed_factions
from src.db.seed.player_seed import PLAYERS, player_seed_uuid, seed_players
from src.db.sqlite_client import SqliteClient
from src.models import Base, Faction, Player


class PlayerSeedTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_client = SqliteClient(
            f"sqlite:///{self.temp_dir.name}/test_campaign.db"
        )
        Base.metadata.create_all(self.db_client.engine)

    def tearDown(self) -> None:
        self.db_client.close()
        self.temp_dir.cleanup()

    def test_inserts_players_once(self):
        with self.db_client.session() as session:
            seed_factions(session)

            self.assertEqual(seed_players(session), len(PLAYERS))

        with self.db_client.session() as session:
            self.assertEqual(seed_players(session), 0)

            players = session.scalars(select(Player).order_by(Player.id)).all()

            self.assertEqual(len(players), len(PLAYERS))
            self.assertEqual(players[0].uuid, player_seed_uuid(PLAYERS[0]["key"]))
            self.assertEqual(
                [p.is_active for p in players], [p["is_active"] for p in PLAYERS]
            )

            self.assertTrue(all(p.created_at == p.updated_at for p in players))

            gabriel = players[0]
            faction = session.get(Faction, gabriel.preferred_faction_id)
            self.assertEqual(faction.name, "Space Marines")

    def test_requires_factions(self):
        with self.assertRaisesRegex(ValueError, "Run seed_factions.sh first"):
            with self.db_client.session() as session:
                seed_players(session)


if __name__ == "__main__":
    unittest.main()
