"""Feature tests for the leaderboard flows through the CLI and the API.

Flow: initial leaderboard, add a match record, check the new ranking.

Run from code/ with:
    python -m unittest tests.feature.test_leaderboard_cli -v
"""

from unittest.mock import patch

from click.testing import CliRunner
from sqlalchemy.exc import OperationalError

from main import cli
from src.api.controllers import leaderboard_controller
from src.api.controllers import match_record_controller
from src.models import Leaderboard
from tests.helpers.leaderboard_case import ELDAR, ORKS, LeaderboardTestCase


class LeaderboardCLITest(LeaderboardTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.runner = CliRunner()

    def invoke(self, args, user_input=None):
        return self.runner.invoke(cli, ["leaderboard", *args], input=user_input)

    def rows(self, output):
        """Return the faction names of the table rows, in order."""

        names = ["Eldar", "Orks", "Space Marines"]
        found = []

        for line in output.splitlines():
            for name in names:
                if f" {name} " in line and name not in found:
                    found.append(name)

        return found

    def test_menu(self):
        result = self.invoke([])

        self.assertEqual(result.exit_code, 0)
        self.assertIn("list-leaderboard", result.output)

    def test_initial_leaderboard(self):
        result = self.invoke(["list-leaderboard"])

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("Dawn of War Leaderboard", result.output)
        self.assertIn("3 factions ranked", result.output)
        self.assertIn("0.00", result.output)
        self.assertEqual(self.rows(result.output), ["Eldar", "Orks", "Space Marines"])

    def test_empty(self):
        with self.db_client.session() as session:
            session.query(Leaderboard).delete()

        result = self.invoke(["list-leaderboard"])

        self.assertEqual(result.exit_code, 0)
        self.assertIn("No leaderboard entries found.", result.output)

    def test_database_error(self):
        with patch(
            "src.cli.leaderboard_cli.LeaderboardService.list_ranking",
            side_effect=OperationalError("SELECT", {}, Exception("no such table")),
        ):
            result = self.invoke(["list-leaderboard"])

        self.assertEqual(result.exit_code, 1)
        self.assertIn("Database operation failed", result.output)

    def test_cli_flow_add_match_record_then_ranking(self):
        orks_participant = self.add_participant(ORKS)

        before = self.invoke(["list-leaderboard"])
        self.assertEqual(self.rows(before.output), ["Eldar", "Orks", "Space Marines"])

        created = self.runner.invoke(
            cli,
            ["matches", "cre-match"],
            input=f"{orks_participant}\nvictory\n",
        )
        self.assertEqual(created.exit_code, 0, created.output)

        after = self.invoke(["list-leaderboard"])

        self.assertEqual(after.exit_code, 0, after.output)
        self.assertEqual(self.rows(after.output), ["Orks", "Eldar", "Space Marines"])
        self.assertIn("100.00", after.output)

    def test_api_flow_add_match_record_then_ranking(self):
        initial = leaderboard_controller.list_leaderboard()
        self.assertEqual(initial[0]["faction"], "Eldar")

        orks_participant = self.add_participant(ORKS)
        eldar_participant = self.add_participant(ELDAR)

        match_record_controller.create_match_record(
            {"participant_id": orks_participant, "result": "victory"}
        )
        match_record_controller.create_match_record(
            {"participant_id": eldar_participant, "result": "defeat"}
        )

        ranking = leaderboard_controller.list_leaderboard()

        self.assertEqual(
            [
                (item["position"], item["faction"], item["win_rate"], item["loss_rate"])
                for item in ranking
            ],
            # Eldar and Space Marines tie on win rate and wins, so the
            # name decides; losses are not a tie-break.
            [
                (1, "Orks", 100.0, 0.0),
                (2, "Eldar", 0.0, 100.0),
                (3, "Space Marines", 0.0, 0.0),
            ],
        )
