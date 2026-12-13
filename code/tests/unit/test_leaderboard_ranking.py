"""Unit tests for the leaderboard rate calculation and ranking order.

No database: entries are plain, unsaved Leaderboard objects.

Run from code/ with:
    python -m unittest tests.unit.test_leaderboard_ranking -v
"""

import unittest

from src.models.faction import Faction
from src.models.leaderboard import Leaderboard
from src.services.leaderboard_service import calculate_rate, rank_entries


def entry(faction_name, win_rate=0.0, total_wins=0):
    return Leaderboard(
        faction=Faction(name=faction_name),
        win_rate=win_rate,
        total_wins=total_wins,
    )


class CalculateRateTest(unittest.TestCase):
    def test_zero_matches_played(self):
        self.assertEqual(calculate_rate(0, 0), 0.0)

    def test_all_and_none(self):
        self.assertEqual(calculate_rate(4, 4), 100.0)
        self.assertEqual(calculate_rate(0, 4), 0.0)

    def test_exact(self):
        self.assertEqual(calculate_rate(1, 2), 50.0)
        self.assertEqual(calculate_rate(1, 4), 25.0)

    def test_rounding_to_2_decimals(self):
        for count, played, expected in [
            (1, 3, 33.33),
            (2, 3, 66.67),
            (1, 7, 14.29),
            (1, 8, 12.5),
        ]:
            with self.subTest(count=count, played=played):
                self.assertEqual(calculate_rate(count, played), expected)

    def test_half_rounds_up(self):
        # 1 / 32 = 3.125 %; round() would give 3.12.
        self.assertEqual(calculate_rate(1, 32), 3.13)

    def test_rate_stays_between_0_and_100(self):
        for played in range(1, 50):
            for count in range(played + 1):
                rate = calculate_rate(count, played)
                self.assertGreaterEqual(rate, 0)
                self.assertLessEqual(rate, 100)
                self.assertEqual(rate, round(rate, 2))


class RankEntriesTest(unittest.TestCase):
    def factions(self, ranking):
        return [ranked.faction.name for _, ranked in ranking]

    def test_empty(self):
        self.assertEqual(rank_entries([]), [])

    def test_win_rate_descending(self):
        ranking = rank_entries(
            [entry("Orks", 25.0), entry("Eldar", 75.0), entry("Necrons", 50.0)]
        )

        self.assertEqual(self.factions(ranking), ["Eldar", "Necrons", "Orks"])

    def test_positions_start_at_1(self):
        ranking = rank_entries([entry("Orks", 10.0), entry("Eldar", 20.0)])

        self.assertEqual([position for position, _ in ranking], [1, 2])

    def test_tie_on_win_rate_higher_wins_first(self):
        ranking = rank_entries(
            [entry("Orks", 50.0, total_wins=1), entry("Tau Empire", 50.0, total_wins=3)]
        )

        self.assertEqual(self.factions(ranking), ["Tau Empire", "Orks"])

    def test_tie_on_win_rate_and_wins_name_a_to_z(self):
        ranking = rank_entries(
            [
                entry("Tyranids", 50.0, total_wins=2),
                entry("eldar", 50.0, total_wins=2),
                entry("Orks", 50.0, total_wins=2),
            ]
        )

        self.assertEqual(self.factions(ranking), ["eldar", "Orks", "Tyranids"])

    def test_all_zero(self):
        ranking = rank_entries([entry("Orks"), entry("Eldar"), entry("Space Marines")])

        self.assertEqual(self.factions(ranking), ["Eldar", "Orks", "Space Marines"])
