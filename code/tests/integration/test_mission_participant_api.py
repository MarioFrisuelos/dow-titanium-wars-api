"""Integration tests for the mission participant API controller.

The controller functions run against an isolated SQLite database.

Run from code/ with:
    python -m unittest tests.integration.test_mission_participant_api -v
"""

from fastapi import HTTPException

from src.api.controllers import mission_participant_controller as controller
from src.models import MatchRecord
from tests.helpers.mission_participant_case import MISSING_ID, ParticipantTestCase


class MissionParticipantAPITest(ParticipantTestCase):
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
            ("POST", "/api/v1/mission-participants"),
            ("GET", "/api/v1/mission-participants"),
            ("GET", "/api/v1/mission-participants/{mission_participant_id}"),
            ("PUT", "/api/v1/mission-participants/{mission_participant_id}"),
            ("DELETE", "/api/v1/mission-participants/{mission_participant_id}"),
        ]:
            with self.subTest(route=expected):
                self.assertIn(expected, routes)

    # Create
    def test_create(self):
        result = controller.create_mission_participant(
            {"mission_id": 2, "faction_id": 3, "team_number": 1}
        )

        self.assertEqual(
            result,
            {
                "id": 3,
                "mission_id": 2,
                "faction_id": 3,
                "team_number": 1,
                "player_id": None,
            },
        )

    def test_create_invalid_input(self):
        error = self.assertHTTPError(
            422, controller.create_mission_participant, {"mission_id": "x"}
        )

        self.assertIn("Mission ID", error.detail)

    def test_create_nonexistent_mission(self):
        error = self.assertHTTPError(
            422,
            controller.create_mission_participant,
            {"mission_id": MISSING_ID, "faction_id": 3},
        )

        self.assertIn("does not exist", error.detail)

    def test_create_nonexistent_faction(self):
        self.assertHTTPError(
            422,
            controller.create_mission_participant,
            {"mission_id": 1, "faction_id": MISSING_ID},
        )

    def test_create_duplicate(self):
        self.assertHTTPError(
            422,
            controller.create_mission_participant,
            {"mission_id": 1, "faction_id": 1},
        )

    # Get
    def test_get(self):
        self.assertEqual(
            controller.get_mission_participant(1),
            {
                "id": 1,
                "mission_id": 1,
                "faction_id": 1,
                "team_number": 1,
                "player_id": None,
            },
        )

    def test_get_not_found(self):
        self.assertHTTPError(404, controller.get_mission_participant, MISSING_ID)

    # List
    def test_list_by_mission(self):
        result = controller.list_mission_participants(mission_id=1)

        self.assertEqual([p["id"] for p in result], [1, 2])

    def test_list_empty_mission(self):
        self.assertEqual(controller.list_mission_participants(mission_id=2), [])

    def test_list_nonexistent_mission(self):
        self.assertHTTPError(
            422, controller.list_mission_participants, mission_id=MISSING_ID
        )

    # Update
    def test_update(self):
        result = controller.update_mission_participant(
            2, {"mission_id": 2, "faction_id": 3}
        )

        self.assertEqual(
            result,
            {
                "id": 2,
                "mission_id": 2,
                "faction_id": 3,
                "team_number": None,
                "player_id": None,
            },
        )

    def test_update_not_found(self):
        self.assertHTTPError(
            404,
            controller.update_mission_participant,
            MISSING_ID,
            {"mission_id": 1, "faction_id": 3},
        )

    def test_update_invalid_input(self):
        self.assertHTTPError(
            422,
            controller.update_mission_participant,
            1,
            {"mission_id": 1, "faction_id": 1, "team_number": 0},
        )

    def test_update_nonexistent_mission(self):
        self.assertHTTPError(
            422,
            controller.update_mission_participant,
            1,
            {"mission_id": MISSING_ID, "faction_id": 1},
        )

    def test_update_duplicate(self):
        self.assertHTTPError(
            422,
            controller.update_mission_participant,
            2,
            {"mission_id": 1, "faction_id": 1},
        )

    # Delete
    def test_delete(self):
        self.assertEqual(
            controller.delete_mission_participant(1), {"deleted": True, "id": 1}
        )
        self.assertEqual(self.count(MatchRecord), 0)

    def test_delete_not_found(self):
        self.assertHTTPError(404, controller.delete_mission_participant, MISSING_ID)
