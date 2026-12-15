"""Integration tests for the player API controller.

The controller functions run against an isolated SQLite database.

Run from code/ with:
    python -m unittest tests.integration.test_player_api -v
"""

from fastapi import HTTPException

from src.api.controllers import player_controller as controller
from src.models import Player
from tests.helpers.player_case import GABRIEL, MISSING_ID, VETERAN, PlayerTestCase


class PlayerAPITest(PlayerTestCase):
    """Call the controller functions the routes are bound to.

    FastAPI's TestClient needs httpx, which is not a project dependency.
    """

    def assertHTTPError(self, status_code, function, *args, **kwargs):
        with self.assertRaises(HTTPException) as context:
            function(*args, **kwargs)

        self.assertEqual(context.exception.status_code, status_code)

        return context.exception

    def test_routes_are_registered(self):
        from src.api.app import app

        paths = app.openapi()["paths"]
        routes = {
            (method.upper(), path)
            for path, operations in paths.items()
            for method in operations
        }

        for expected in [
            ("POST", "/api/v1/players"),
            ("GET", "/api/v1/players"),
            ("GET", "/api/v1/players/{player_id}"),
            ("PUT", "/api/v1/players/{player_id}"),
            ("DELETE", "/api/v1/players/{player_id}"),
        ]:
            with self.subTest(route=expected):
                self.assertIn(expected, routes)

    # Create
    def test_create(self):
        result = controller.create_player(
            {
                "nickname": " Commissar ",
                "email": "Commissar@Example.com",
                "preferred_faction_id": 2,
            }
        )

        self.assertEqual(result["id"], 4)
        self.assertEqual(result["nickname"], "Commissar")
        self.assertEqual(result["email"], "commissar@example.com")
        self.assertEqual(result["preferred_faction_id"], 2)
        self.assertIs(result["is_active"], True)
        self.assertEqual(len(result["uuid"]), 36)
        self.assertTrue(result["created_at"].endswith("+00:00"))
        self.assertEqual(result["created_at"], result["updated_at"])

    def test_create_invalid_input(self):
        error = self.assertHTTPError(422, controller.create_player, {"nickname": "  "})

        self.assertEqual(error.detail, "Player nickname cannot be empty.")
        self.assertEqual(self.count(Player), 3)

    def test_create_duplicate_nickname(self):
        error = self.assertHTTPError(
            422, controller.create_player, {"nickname": "gabriel"}
        )

        self.assertIn("already taken", error.detail)

    def test_create_nonexistent_faction(self):
        error = self.assertHTTPError(
            422,
            controller.create_player,
            {"nickname": "Commissar", "preferred_faction_id": MISSING_ID},
        )

        self.assertEqual(error.detail, "Faction with ID 999 does not exist.")

    # List
    def test_list(self):
        result = controller.list_players(is_active=None, limit=None, offset=0)

        self.assertEqual(
            [player["nickname"] for player in result],
            ["Gabriel", "Warboss", "Veteran"],
        )

    def test_list_filters_and_paginates(self):
        active = controller.list_players(is_active=True, limit=None, offset=0)
        retired = controller.list_players(is_active=False, limit=None, offset=0)
        page = controller.list_players(is_active=None, limit=1, offset=1)

        self.assertEqual([p["id"] for p in active], [1, 2])
        self.assertEqual([p["id"] for p in retired], [3])
        self.assertEqual([p["id"] for p in page], [2])

    # Get
    def test_get(self):
        result = controller.get_player(GABRIEL)

        self.assertEqual(
            {key: result[key] for key in ["id", "nickname", "email", "is_active"]},
            {
                "id": 1,
                "nickname": "Gabriel",
                "email": "gabriel@example.com",
                "is_active": True,
            },
        )
        self.assertEqual(result["created_at"], "2026-01-01T12:00:00+00:00")

    def test_get_not_found(self):
        error = self.assertHTTPError(404, controller.get_player, MISSING_ID)

        self.assertEqual(error.detail, "Player not found.")

    # Update
    def test_update_is_full_replace(self):
        before = controller.get_player(GABRIEL)

        result = controller.update_player(
            GABRIEL,
            {
                "nickname": "Angelos",
                "uuid": "00000000-0000-0000-0000-000000000000",
                "created_at": "2000-01-01T00:00:00Z",
            },
        )

        self.assertEqual(result["nickname"], "Angelos")
        self.assertIsNone(result["email"])
        self.assertIsNone(result["preferred_faction_id"])
        self.assertIs(result["is_active"], True)
        self.assertEqual(result["uuid"], before["uuid"])
        self.assertEqual(result["created_at"], before["created_at"])
        self.assertNotEqual(result["updated_at"], before["updated_at"])

    def test_update_invalid_input(self):
        self.assertHTTPError(
            422,
            controller.update_player,
            GABRIEL,
            {"nickname": "Gabriel", "email": "nope"},
        )

    def test_update_duplicate_email(self):
        error = self.assertHTTPError(
            422,
            controller.update_player,
            2,
            {"nickname": "Warboss", "email": "GABRIEL@example.com"},
        )

        self.assertIn("already in use", error.detail)

    def test_update_not_found(self):
        self.assertHTTPError(
            404, controller.update_player, MISSING_ID, {"nickname": "Nobody"}
        )

    # Delete (retire)
    def test_delete(self):
        result = controller.delete_player(GABRIEL)

        self.assertEqual(result, {"deleted": True, "id": GABRIEL})
        self.assertFalse(self.saved(Player, GABRIEL).is_active)
        self.assertEqual(self.count(Player), 3)

    def test_delete_already_retired(self):
        result = controller.delete_player(VETERAN)

        self.assertEqual(result, {"deleted": True, "id": VETERAN})

    def test_delete_not_found(self):
        self.assertHTTPError(404, controller.delete_player, MISSING_ID)
