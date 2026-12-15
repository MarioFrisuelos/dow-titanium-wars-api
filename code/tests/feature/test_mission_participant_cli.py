"""Feature tests for the `participants` CLI flows.

Run from code/ with:
    python -m unittest tests.feature.test_mission_participant_cli -v
"""

from click.testing import CliRunner

from main import cli
from src.models import (
    MatchRecord,
    MissionParticipant,
)
from tests.helpers.mission_participant_case import MISSING_ID, ParticipantTestCase


class MissionParticipantCLITest(ParticipantTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.runner = CliRunner()

    def invoke(self, args, user_input=None):
        return self.runner.invoke(cli, ["participants", *args], input=user_input)

    def test_menu(self):
        result = self.invoke([])

        self.assertEqual(result.exit_code, 0)
        self.assertIn("list-participants", result.output)

    # Create: prompts are mission ID, faction ID, team number, player ID.
    def test_create(self):
        result = self.invoke(["cre-participant"], "2\n3\n4\n\n")

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("Participant created successfully", result.output)
        self.assertIn("Eldar", result.output)
        self.assertEqual(self.count(MissionParticipant), 3)

    def test_create_without_team(self):
        result = self.invoke(["cre-participant"], "2\n3\nnone\nnone\n")

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("Not specified", result.output)

    def test_create_nonexistent_mission(self):
        result = self.invoke(["cre-participant"], f"{MISSING_ID}\n")

        self.assertEqual(result.exit_code, 1)
        self.assertIn("Mission with ID 999 does not exist.", result.output)

    def test_create_nonexistent_faction(self):
        result = self.invoke(["cre-participant"], f"1\n{MISSING_ID}\n1\n\n")

        self.assertEqual(result.exit_code, 1)
        self.assertIn("Faction with ID 999 does not exist.", result.output)

    def test_create_duplicate(self):
        result = self.invoke(["cre-participant"], "1\n1\n1\n\n")

        self.assertEqual(result.exit_code, 1)
        self.assertIn("already takes part", result.output)

    def test_create_invalid_team(self):
        result = self.invoke(["cre-participant"], "1\n3\nblue\n\n")

        self.assertEqual(result.exit_code, 1)
        self.assertIn("Team number must be a positive integer.", result.output)

    # Get
    def test_get(self):
        result = self.invoke(["get-participant", "1"])

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("Participant Details", result.output)
        self.assertIn("Space Marines", result.output)
        self.assertIn("victory", result.output)

    def test_get_not_found(self):
        result = self.invoke(["get-participant", str(MISSING_ID)])

        self.assertEqual(result.exit_code, 1)
        self.assertIn("Participant with ID 999 does not exist.", result.output)

    def test_get_invalid_id(self):
        result = self.invoke(["get-participant", "abc"])

        self.assertEqual(result.exit_code, 2)

    # List
    def test_list(self):
        result = self.invoke(["list-participants", "1"])

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("2 participants", result.output)
        self.assertIn("Orks", result.output)

    def test_list_empty_mission(self):
        result = self.invoke(["list-participants", "2"])

        self.assertEqual(result.exit_code, 0)
        self.assertIn("No participants found.", result.output)

    def test_list_nonexistent_mission(self):
        result = self.invoke(["list-participants", str(MISSING_ID)])

        self.assertEqual(result.exit_code, 1)
        self.assertIn("Mission with ID 999 does not exist.", result.output)

    def test_list_invalid_id(self):
        result = self.invoke(["list-participants", "0"])

        self.assertEqual(result.exit_code, 2)

    # Update: Enter keeps the existing value.
    def test_update(self):
        result = self.invoke(["up-participant", "2"], "2\n3\nnone\n\n")

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("Participant updated successfully", result.output)

        with self.db_client.session() as session:
            saved = session.get(MissionParticipant, 2)

            self.assertEqual(
                (saved.mission_id, saved.faction_id, saved.team_number),
                (2, 3, None),
            )

    def test_update_keeps_defaults(self):
        result = self.invoke(["up-participant", "1"], "\n\n\n\n")

        self.assertEqual(result.exit_code, 0, result.output)

        with self.db_client.session() as session:
            saved = session.get(MissionParticipant, 1)

            self.assertEqual(
                (saved.mission_id, saved.faction_id, saved.team_number), (1, 1, 1)
            )

    def test_update_not_found(self):
        result = self.invoke(["up-participant", str(MISSING_ID)])

        self.assertEqual(result.exit_code, 1)
        self.assertIn("Participant with ID 999 does not exist.", result.output)

    def test_update_nonexistent_mission(self):
        result = self.invoke(["up-participant", "1"], f"{MISSING_ID}\n\n\n\n")

        self.assertEqual(result.exit_code, 1)
        self.assertIn("Mission with ID 999 does not exist.", result.output)

    def test_update_duplicate(self):
        result = self.invoke(["up-participant", "2"], "1\n1\n\n\n")

        self.assertEqual(result.exit_code, 1)
        self.assertIn("already takes part", result.output)

    def test_update_invalid_team(self):
        result = self.invoke(["up-participant", "1"], "\n\n0\n\n")

        self.assertEqual(result.exit_code, 1)
        self.assertIn("Team number must be a positive integer.", result.output)

    # Delete
    def test_delete(self):
        result = self.invoke(["de-participant", "1"], "y\n")

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("Participant deleted successfully", result.output)
        self.assertEqual(self.count(MissionParticipant), 1)
        self.assertEqual(self.count(MatchRecord), 0)

    def test_delete_cancelled(self):
        result = self.invoke(["de-participant", "1"], "n\n")

        self.assertEqual(result.exit_code, 0)
        self.assertIn("Participant deletion cancelled.", result.output)
        self.assertEqual(self.count(MissionParticipant), 2)

    def test_delete_not_found(self):
        result = self.invoke(["de-participant", str(MISSING_ID)])

        self.assertEqual(result.exit_code, 1)
        self.assertIn("Participant with ID 999 does not exist.", result.output)

    def test_delete_invalid_id(self):
        result = self.invoke(["de-participant", "-1"])

        self.assertEqual(result.exit_code, 2)
