"""Feature tests for the `players` CLI flows, and the player prompt and
columns in the `participants` and `matches` CLIs.

Run from code/ with:
    python -m unittest tests.feature.test_player_cli -v
"""

from click.testing import CliRunner

from main import cli
from src.models import MissionParticipant, Player
from tests.helpers.player_case import GABRIEL, MISSING_ID, VETERAN, PlayerTestCase


class PlayerCLITest(PlayerTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.runner = CliRunner()

    def invoke(self, args, user_input=None):
        return self.runner.invoke(cli, args, input=user_input)

    def test_menu(self):
        result = self.invoke(["players"])

        self.assertEqual(result.exit_code, 0)
        self.assertIn("list-players", result.output)

    def test_main_menu_lists_players(self):
        result = self.invoke(["menu", "show"])

        self.assertIn(">> players", result.output)

    # Create: prompts are nickname, email, preferred faction ID.
    def test_create(self):
        result = self.invoke(["players", "cre-player"], "Commissar\nC@Example.com\n2\n")

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("Player created successfully", result.output)
        self.assertIn("c@example.com", result.output)
        self.assertIn("Orks", result.output)
        self.assertEqual(self.count(Player), 4)

    def test_create_with_defaults(self):
        result = self.invoke(["players", "cre-player"], "Commissar\n\n\n")

        self.assertEqual(result.exit_code, 0, result.output)

        saved = self.saved(Player, 4)

        self.assertIsNone(saved.email)
        self.assertIsNone(saved.preferred_faction_id)
        self.assertTrue(saved.is_active)

    def test_create_duplicate_nickname(self):
        result = self.invoke(["players", "cre-player"], "GABRIEL\n\n\n")

        self.assertEqual(result.exit_code, 1)
        self.assertIn("already taken", result.output)
        self.assertEqual(self.count(Player), 3)

    def test_create_invalid_email(self):
        result = self.invoke(["players", "cre-player"], "Commissar\nnope\n\n")

        self.assertEqual(result.exit_code, 1)
        self.assertIn("Player email is not a valid email address.", result.output)

    def test_create_invalid_faction(self):
        result = self.invoke(["players", "cre-player"], "Commissar\n\nblue\n")

        self.assertEqual(result.exit_code, 1)
        self.assertIn("Preferred faction ID must be a positive integer.", result.output)

    def test_create_nonexistent_faction(self):
        result = self.invoke(["players", "cre-player"], f"Commissar\n\n{MISSING_ID}\n")

        self.assertEqual(result.exit_code, 1)
        self.assertIn("Faction with ID 999 does not exist.", result.output)

    # Get
    def test_get(self):
        result = self.invoke(["players", "get-player", str(GABRIEL)])

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("Player Details", result.output)
        self.assertIn("gabriel@example.com", result.output)
        self.assertIn("Space Marines", result.output)
        self.assertIn("2026-01-01 12:00 UTC", result.output)

    def test_get_not_found(self):
        result = self.invoke(["players", "get-player", str(MISSING_ID)])

        self.assertEqual(result.exit_code, 1)
        self.assertIn("Player with ID 999 does not exist.", result.output)

    def test_get_invalid_id(self):
        result = self.invoke(["players", "get-player", "0"])

        self.assertEqual(result.exit_code, 2)

    # List
    def test_list(self):
        result = self.invoke(["players", "list-players"])

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("Dawn of War Players", result.output)
        self.assertIn("3 players", result.output)
        self.assertIn("Veteran", result.output)

    def test_list_active(self):
        result = self.invoke(["players", "list-players", "--active"])

        self.assertIn("2 players", result.output)
        self.assertNotIn("Veteran", result.output)

    def test_list_inactive(self):
        result = self.invoke(["players", "list-players", "--inactive"])

        self.assertIn("1 players", result.output)
        self.assertIn("Veteran", result.output)

    # Update: prompts are nickname, email, faction ID, active. Enter keeps.
    def test_update(self):
        result = self.invoke(
            ["players", "up-player", str(GABRIEL)], "Angelos\nnone\nnone\nn\n"
        )

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("Player updated successfully", result.output)

        saved = self.saved(Player, GABRIEL)

        self.assertEqual(
            (
                saved.nickname,
                saved.email,
                saved.preferred_faction_id,
                saved.is_active,
            ),
            ("Angelos", None, None, False),
        )

    def test_update_keeps_defaults(self):
        result = self.invoke(["players", "up-player", str(GABRIEL)], "\n\n\n\n")

        self.assertEqual(result.exit_code, 0, result.output)

        saved = self.saved(Player, GABRIEL)

        self.assertEqual(
            (saved.nickname, saved.email, saved.preferred_faction_id, saved.is_active),
            ("Gabriel", "gabriel@example.com", 1, True),
        )

    def test_update_reactivates(self):
        result = self.invoke(["players", "up-player", str(VETERAN)], "\n\n\ny\n")

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertTrue(self.saved(Player, VETERAN).is_active)

    def test_update_duplicate_nickname(self):
        result = self.invoke(["players", "up-player", "2"], "gabriel\n\n\n\n")

        self.assertEqual(result.exit_code, 1)
        self.assertIn("already taken", result.output)

    def test_update_not_found(self):
        result = self.invoke(["players", "up-player", str(MISSING_ID)])

        self.assertEqual(result.exit_code, 1)
        self.assertIn("Player with ID 999 does not exist.", result.output)

    # Delete (retire)
    def test_delete(self):
        result = self.invoke(["players", "de-player", str(GABRIEL)], "y\n")

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("Player retired successfully", result.output)
        self.assertFalse(self.saved(Player, GABRIEL).is_active)
        self.assertEqual(self.count(Player), 3)

    def test_delete_cancelled(self):
        result = self.invoke(["players", "de-player", str(GABRIEL)], "n\n")

        self.assertEqual(result.exit_code, 0)
        self.assertIn("Player retirement cancelled.", result.output)
        self.assertTrue(self.saved(Player, GABRIEL).is_active)

    def test_delete_not_found(self):
        result = self.invoke(["players", "de-player", str(MISSING_ID)])

        self.assertEqual(result.exit_code, 1)
        self.assertIn("Player with ID 999 does not exist.", result.output)

    # Player in the participants and matches CLIs
    def test_participant_create_with_player(self):
        # Prompts: mission ID, faction ID, team number, player ID.
        result = self.invoke(["participants", "cre-participant"], "2\n3\nnone\n2\n")

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("Warboss", result.output)
        self.assertEqual(self.saved(MissionParticipant, 3).player_id, 2)

    def test_participant_create_with_retired_player(self):
        result = self.invoke(
            ["participants", "cre-participant"], f"2\n3\nnone\n{VETERAN}\n"
        )

        self.assertEqual(result.exit_code, 1)
        self.assertIn("retired", result.output)

    def test_participant_create_invalid_player(self):
        result = self.invoke(["participants", "cre-participant"], "2\n3\nnone\nbob\n")

        self.assertEqual(result.exit_code, 1)
        self.assertIn("Player ID must be a positive integer.", result.output)

    def test_participant_update_keeps_player(self):
        result = self.invoke(["participants", "up-participant", "1"], "\n\n\n\n")

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertEqual(self.saved(MissionParticipant, 1).player_id, GABRIEL)

    def test_participant_list_shows_player(self):
        result = self.invoke(["participants", "list-participants", "1"])

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("Player", result.output)
        self.assertIn("Gabriel", result.output)

    def test_match_shows_player(self):
        get_result = self.invoke(["matches", "get-match", "1"])
        list_result = self.invoke(["matches", "list-matches", "1"])

        self.assertIn("Gabriel (ID 1)", get_result.output)
        self.assertIn("Gabriel", list_result.output)

    def test_match_create_takes_participant_player(self):
        self.invoke(["participants", "cre-participant"], "2\n3\nnone\n2\n")

        result = self.invoke(["matches", "cre-match"], "3\nvictory\n")

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("played by Warboss", result.output)
        self.assertIn("Warboss (ID 2)", result.output)
