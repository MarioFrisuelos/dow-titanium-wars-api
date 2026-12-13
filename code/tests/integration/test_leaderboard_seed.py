"""Integration tests for the leaderboard fixtures.

Run from code/ with:
    python -m unittest tests.integration.test_leaderboard_seed -v
"""

from datetime import datetime, timezone

from src.db.seed.leaderboard_seed import seed_leaderboard
from src.models import Faction, Leaderboard
from src.models.enums import FactionAlignment
from tests.helpers.leaderboard_case import LeaderboardTestCase


class LeaderboardSeedTest(LeaderboardTestCase):
    def test_one_row_per_faction_with_zero_values(self):
        self.assertEqual(self.count(Leaderboard), self.count(Faction))

        for name in ["Space Marines", "Orks", "Eldar"]:
            with self.subTest(faction=name):
                saved = self.entry(name)

                self.assertEqual(
                    (
                        saved.total_wins,
                        saved.total_losses,
                        saved.win_rate,
                        saved.loss_rate,
                    ),
                    (0, 0, 0.0, 0.0),
                )
                self.assertIsNotNone(saved.last_updated)

    def test_last_updated_is_load_time(self):
        before = datetime.now(timezone.utc)

        with self.db_client.session() as session:
            session.add(Faction(name="Necrons", alignment=FactionAlignment.XENOS))
            session.flush()
            seed_leaderboard(session)

        last_updated = self.entry("Necrons").last_updated.replace(tzinfo=timezone.utc)

        self.assertGreaterEqual(last_updated, before.replace(microsecond=0))

    def test_second_run_inserts_nothing(self):
        first = self.entry("Orks")

        with self.db_client.session() as session:
            inserted = seed_leaderboard(session)

        self.assertEqual(inserted, 0)
        self.assertEqual(self.count(Leaderboard), 3)
        self.assertEqual(self.entry("Orks").last_updated, first.last_updated)

    def test_existing_rows_are_kept(self):
        with self.db_client.session() as session:
            orks = session.get(Leaderboard, 2)
            orks.total_wins = 5

        with self.db_client.session() as session:
            seed_leaderboard(session)

        self.assertEqual(self.entry("Orks").total_wins, 5)

    def test_faction_added_later_gets_a_row(self):
        with self.db_client.session() as session:
            session.add(Faction(name="Necrons", alignment=FactionAlignment.XENOS))
            session.flush()
            inserted = seed_leaderboard(session)

        self.assertEqual(inserted, 1)
        self.assertEqual(self.entry("Necrons").total_wins, 0)
        self.assertEqual(self.count(Leaderboard), 4)

    def test_no_factions(self):
        with self.db_client.session() as session:
            session.query(Leaderboard).delete()
            session.query(Faction).delete()
            inserted = seed_leaderboard(session)

        self.assertEqual(inserted, 0)
        self.assertEqual(self.count(Leaderboard), 0)
