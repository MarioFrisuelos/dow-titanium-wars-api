"""Integration tests for LeaderboardService and the match record hook.

The services run against an isolated SQLite database.

Run from code/ with:
    python -m unittest tests.integration.test_leaderboard_service -v
"""

from datetime import timezone

from src.models import Faction, Leaderboard, MatchRecord
from src.models.enums import FactionAlignment, MatchResult
from src.schemas.match_record_dto import MatchRecordDTO
from src.services.leaderboard_service import LeaderboardService
from src.services.match_record_service import MatchRecordService
from tests.helpers.leaderboard_case import (
    ELDAR,
    ORKS,
    SPACE_MARINES,
    LeaderboardTestCase,
)


class LeaderboardServiceTest(LeaderboardTestCase):
    def ranking(self):
        with self.db_client.session() as session:
            return [
                (position, entry.faction.name)
                for position, entry in LeaderboardService(session).list_ranking()
            ]

    def totals(self, faction_name):
        saved = self.entry(faction_name)

        return (saved.total_wins, saved.total_losses, saved.win_rate, saved.loss_rate)

    # Update after a match record is created
    def test_victory(self):
        self.record(SPACE_MARINES, MatchResult.VICTORY)

        self.assertEqual(self.totals("Space Marines"), (1, 0, 100.0, 0.0))

    def test_defeat(self):
        self.record(ORKS, MatchResult.DEFEAT)

        self.assertEqual(self.totals("Orks"), (0, 1, 0.0, 100.0))

    def test_draw_counts_as_played_in_neither_column(self):
        self.record(ELDAR, MatchResult.VICTORY)
        self.record(ELDAR, MatchResult.DRAW)

        self.assertEqual(self.totals("Eldar"), (1, 0, 50.0, 0.0))

    def test_only_draws(self):
        self.record(ELDAR, MatchResult.DRAW)

        self.assertEqual(self.totals("Eldar"), (0, 0, 0.0, 0.0))

    def test_rates_rounded_to_2_decimals(self):
        self.record(ORKS, MatchResult.VICTORY)
        self.record(ORKS, MatchResult.DEFEAT)
        self.record(ORKS, MatchResult.DEFEAT)

        self.assertEqual(self.totals("Orks"), (1, 2, 33.33, 66.67))

    def test_only_the_involved_faction_changes(self):
        orks_before = self.entry("Orks").last_updated

        self.record(SPACE_MARINES, MatchResult.VICTORY)

        self.assertEqual(self.totals("Orks"), (0, 0, 0.0, 0.0))
        self.assertEqual(self.entry("Orks").last_updated, orks_before)

    def test_last_updated_changes(self):
        before = self.entry("Space Marines").last_updated

        self.record(SPACE_MARINES, MatchResult.VICTORY)

        after = self.entry("Space Marines").last_updated
        self.assertGreater(after, before)

        self.record(SPACE_MARINES, MatchResult.VICTORY)

        self.assertGreater(self.entry("Space Marines").last_updated, after)

    def test_last_updated_is_utc(self):
        self.record(SPACE_MARINES, MatchResult.VICTORY)

        with self.db_client.session() as session:
            entry = LeaderboardService(session).record_result(SPACE_MARINES)

            self.assertEqual(entry.last_updated.tzinfo, timezone.utc)

    def test_missing_row_rolls_back_the_match_record(self):
        with self.db_client.session() as session:
            session.add(Faction(name="Necrons", alignment=FactionAlignment.XENOS))

        participant_id = self.add_participant(4)

        with self.assertRaisesRegex(
            ValueError,
            "Faction 'Necrons' has no leaderboard entry. Run seed_leaderboard.sh.",
        ):
            with self.db_client.session() as session:
                MatchRecordService(session).create(
                    MatchRecordDTO(
                        participant_id=participant_id,
                        result=MatchResult.VICTORY,
                    )
                )

        self.assertEqual(self.count(MatchRecord), 0)

    def test_nonexistent_faction(self):
        with self.assertRaisesRegex(ValueError, "Faction with ID 999 does not exist."):
            with self.db_client.session() as session:
                LeaderboardService(session).record_result(999)

    # Ranking
    def test_initial_ranking_is_alphabetical(self):
        self.assertEqual(
            self.ranking(),
            [(1, "Eldar"), (2, "Orks"), (3, "Space Marines")],
        )

    def test_order_by_win_rate(self):
        self.record(ORKS, MatchResult.VICTORY)
        self.record(ELDAR, MatchResult.VICTORY)
        self.record(ELDAR, MatchResult.DEFEAT)
        self.record(SPACE_MARINES, MatchResult.DEFEAT)

        self.assertEqual(
            self.ranking(),
            [(1, "Orks"), (2, "Eldar"), (3, "Space Marines")],
        )

    def test_tie_on_win_rate_higher_wins_first(self):
        self.record(ORKS, MatchResult.VICTORY)
        self.record(ELDAR, MatchResult.VICTORY)
        self.record(ELDAR, MatchResult.VICTORY)

        self.assertEqual(self.ranking()[:2], [(1, "Eldar"), (2, "Orks")])

    def test_tie_on_win_rate_and_wins_name_a_to_z(self):
        self.record(SPACE_MARINES, MatchResult.VICTORY)
        self.record(ORKS, MatchResult.VICTORY)

        self.assertEqual(self.ranking()[:2], [(1, "Orks"), (2, "Space Marines")])

    def test_empty(self):
        with self.db_client.session() as session:
            session.query(Leaderboard).delete()

        self.assertEqual(self.ranking(), [])
