"""Feature tests for the `matches` CLI flows.

Run from code/ with:
    python -m unittest tests.feature.test_match_record_cli -v
"""

from click.testing import CliRunner

from main import cli
from src.models import (
    MatchRecord,
    MissionParticipant,
)
from src.models.enums import MatchResult
from tests.helpers.match_record_case import MISSING_ID, RECORDED_AT, MatchRecordTestCase


class MatchRecordCLITest(MatchRecordTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.runner = CliRunner()

    def invoke(self, args, user_input=None):
        return self.runner.invoke(cli, ["matches", *args], input=user_input)

    def test_menu(self):
        result = self.invoke([])

        self.assertEqual(result.exit_code, 0)
        self.assertIn("list-matches", result.output)

    # Create: prompts are participant ID, result.
    def test_create(self):
        result = self.invoke(["cre-match"], "2\ndefeat\n")

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("Match record created successfully", result.output)
        self.assertIn("Orks", result.output)
        self.assertEqual(self.count(MatchRecord), 2)

    def test_create_nonexistent_participant(self):
        result = self.invoke(["cre-match"], f"{MISSING_ID}\n")

        self.assertEqual(result.exit_code, 1)
        self.assertIn("Participant with ID 999 does not exist.", result.output)

    def test_create_duplicate(self):
        result = self.invoke(["cre-match"], "1\ndraw\n")

        self.assertEqual(result.exit_code, 1)
        self.assertIn("already has a match record", result.output)

    def test_create_invalid_result(self):
        result = self.invoke(["cre-match"], "2\nwin\n")

        self.assertEqual(result.exit_code, 1)
        self.assertIn("Result must be one of: victory, defeat, draw.", result.output)
        self.assertEqual(self.count(MatchRecord), 1)

    def test_create_invalid_participant_id(self):
        result = self.invoke(["cre-match"], "abc\n")

        self.assertNotEqual(result.exit_code, 0)
        self.assertEqual(self.count(MatchRecord), 1)

    # Get
    def test_get(self):
        result = self.invoke(["get-match", "1"])

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("Match Record Details", result.output)
        self.assertIn("Space Marines", result.output)
        self.assertIn("victory", result.output)
        self.assertIn("2026-01-01 12:00 UTC", result.output)

    def test_get_not_found(self):
        result = self.invoke(["get-match", str(MISSING_ID)])

        self.assertEqual(result.exit_code, 1)
        self.assertIn("Match record with ID 999 does not exist.", result.output)

    def test_get_invalid_id(self):
        result = self.invoke(["get-match", "abc"])

        self.assertEqual(result.exit_code, 2)

    # List
    def test_list(self):
        self.invoke(["cre-match"], "2\ndefeat\n")

        result = self.invoke(["list-matches", "1"])

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("2 match records", result.output)
        self.assertIn("Orks", result.output)

    def test_list_empty_mission(self):
        result = self.invoke(["list-matches", "2"])

        self.assertEqual(result.exit_code, 0)
        self.assertIn("No match records found.", result.output)

    def test_list_nonexistent_mission(self):
        result = self.invoke(["list-matches", str(MISSING_ID)])

        self.assertEqual(result.exit_code, 1)
        self.assertIn("Mission with ID 999 does not exist.", result.output)

    def test_list_invalid_id(self):
        result = self.invoke(["list-matches", "0"])

        self.assertEqual(result.exit_code, 2)

    # Update: Enter keeps the existing value.
    def test_update(self):
        result = self.invoke(["up-match", "1"], "3\ndraw\n")

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("Match record updated successfully", result.output)
        self.assertIn("Eldar", result.output)

        saved = self.saved(1)

        self.assertEqual((saved.participant_id, saved.result), (3, MatchResult.DRAW))

    def test_update_keeps_defaults(self):
        result = self.invoke(["up-match", "1"], "\n\n")

        self.assertEqual(result.exit_code, 0, result.output)

        saved = self.saved(1)

        self.assertEqual(
            (saved.participant_id, saved.result, saved.recorded_at),
            (1, MatchResult.VICTORY, RECORDED_AT.replace(tzinfo=None)),
        )

    def test_update_not_found(self):
        result = self.invoke(["up-match", str(MISSING_ID)])

        self.assertEqual(result.exit_code, 1)
        self.assertIn("Match record with ID 999 does not exist.", result.output)

    def test_update_nonexistent_participant(self):
        result = self.invoke(["up-match", "1"], f"{MISSING_ID}\n\n")

        self.assertEqual(result.exit_code, 1)
        self.assertIn("Participant with ID 999 does not exist.", result.output)

    def test_update_duplicate(self):
        self.invoke(["cre-match"], "2\ndefeat\n")

        result = self.invoke(["up-match", "1"], "2\n\n")

        self.assertEqual(result.exit_code, 1)
        self.assertIn("already has a match record", result.output)

    def test_update_invalid_result(self):
        result = self.invoke(["up-match", "1"], "\nwon\n")

        self.assertEqual(result.exit_code, 1)
        self.assertIn("Result must be one of: victory, defeat, draw.", result.output)
        self.assertEqual(self.saved(1).result, MatchResult.VICTORY)

    # Delete
    def test_delete(self):
        result = self.invoke(["de-match", "1"], "y\n")

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("Match record deleted successfully", result.output)
        self.assertEqual(self.count(MatchRecord), 0)
        self.assertEqual(self.count(MissionParticipant), 3)

    def test_delete_cancelled(self):
        result = self.invoke(["de-match", "1"], "n\n")

        self.assertEqual(result.exit_code, 0)
        self.assertIn("Match record deletion cancelled.", result.output)
        self.assertEqual(self.count(MatchRecord), 1)

    def test_delete_not_found(self):
        result = self.invoke(["de-match", str(MISSING_ID)])

        self.assertEqual(result.exit_code, 1)
        self.assertIn("Match record with ID 999 does not exist.", result.output)

    def test_delete_invalid_id(self):
        result = self.invoke(["de-match", "-1"])

        self.assertEqual(result.exit_code, 2)
