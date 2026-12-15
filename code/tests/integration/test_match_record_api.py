"""Integration tests for the match record API controller.

The controller functions run against an isolated SQLite database.

Run from code/ with:
    python -m unittest tests.integration.test_match_record_api -v
"""

from fastapi import HTTPException

from src.api.controllers import match_record_controller as controller
from src.models import MatchRecord
from tests.helpers.match_record_case import MISSING_ID, MatchRecordTestCase


class MatchRecordAPITest(MatchRecordTestCase):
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
            ("POST", "/api/v1/match-records"),
            ("GET", "/api/v1/match-records"),
            ("GET", "/api/v1/match-records/{match_record_id}"),
            ("PUT", "/api/v1/match-records/{match_record_id}"),
            ("DELETE", "/api/v1/match-records/{match_record_id}"),
        ]:
            with self.subTest(route=expected):
                self.assertIn(expected, routes)

    # Create
    def test_create(self):
        result = controller.create_match_record(
            {
                "participant_id": 2,
                "result": "defeat",
                "recorded_at": "2026-01-01T12:00:00Z",
            }
        )

        self.assertEqual(
            result,
            {
                "id": 2,
                "participant_id": 2,
                "result": "defeat",
                "recorded_at": "2026-01-01T12:00:00+00:00",
                "player_id": None,
            },
        )

    def test_create_sets_recorded_at(self):
        result = controller.create_match_record({"participant_id": 2, "result": "draw"})

        self.assertTrue(result["recorded_at"].endswith("+00:00"))

    def test_create_invalid_input(self):
        error = self.assertHTTPError(
            422,
            controller.create_match_record,
            {"participant_id": "x", "result": "draw"},
        )

        self.assertIn("Participant ID", error.detail)

    def test_create_invalid_result(self):
        error = self.assertHTTPError(
            422,
            controller.create_match_record,
            {"participant_id": 2, "result": "win"},
        )

        self.assertIn("Result must be one of", error.detail)

    def test_create_nonexistent_participant(self):
        error = self.assertHTTPError(
            422,
            controller.create_match_record,
            {"participant_id": MISSING_ID, "result": "draw"},
        )

        self.assertIn("does not exist", error.detail)

    def test_create_duplicate(self):
        error = self.assertHTTPError(
            422,
            controller.create_match_record,
            {"participant_id": 1, "result": "draw"},
        )

        self.assertIn("already has a match record", error.detail)

    # Get
    def test_get(self):
        self.assertEqual(
            controller.get_match_record(1),
            {
                "id": 1,
                "participant_id": 1,
                "result": "victory",
                "recorded_at": "2026-01-01T12:00:00+00:00",
                "player_id": None,
            },
        )

    def test_get_not_found(self):
        self.assertHTTPError(404, controller.get_match_record, MISSING_ID)

    # List
    def test_list_by_mission(self):
        controller.create_match_record({"participant_id": 2, "result": "defeat"})

        result = controller.list_match_records(mission_id=1, participant_id=None)

        self.assertEqual([r["participant_id"] for r in result], [1, 2])

    def test_list_empty_mission(self):
        self.assertEqual(
            controller.list_match_records(mission_id=2, participant_id=None), []
        )

    def test_list_nonexistent_mission(self):
        self.assertHTTPError(
            422,
            controller.list_match_records,
            mission_id=MISSING_ID,
            participant_id=None,
        )

    def test_list_by_participant(self):
        result = controller.list_match_records(mission_id=None, participant_id=1)

        self.assertEqual([r["id"] for r in result], [1])

    def test_list_nonexistent_participant(self):
        self.assertHTTPError(
            422,
            controller.list_match_records,
            mission_id=None,
            participant_id=MISSING_ID,
        )

    def test_list_needs_exactly_one_filter(self):
        for filters in [
            {"mission_id": None, "participant_id": None},
            {"mission_id": 1, "participant_id": 1},
        ]:
            with self.subTest(filters=filters):
                self.assertHTTPError(422, controller.list_match_records, **filters)

    # Update
    def test_update(self):
        result = controller.update_match_record(
            1, {"participant_id": 3, "result": "draw"}
        )

        self.assertEqual(
            result,
            {
                "id": 1,
                "participant_id": 3,
                "result": "draw",
                "recorded_at": "2026-01-01T12:00:00+00:00",
                "player_id": None,
            },
        )

    def test_update_not_found(self):
        self.assertHTTPError(
            404,
            controller.update_match_record,
            MISSING_ID,
            {"participant_id": 2, "result": "draw"},
        )

    def test_update_invalid_input(self):
        self.assertHTTPError(
            422,
            controller.update_match_record,
            1,
            {"participant_id": 0, "result": "draw"},
        )

    def test_update_invalid_result(self):
        self.assertHTTPError(
            422,
            controller.update_match_record,
            1,
            {"participant_id": 1, "result": "won"},
        )

    def test_update_nonexistent_participant(self):
        self.assertHTTPError(
            422,
            controller.update_match_record,
            1,
            {"participant_id": MISSING_ID, "result": "draw"},
        )

    def test_update_duplicate(self):
        controller.create_match_record({"participant_id": 2, "result": "defeat"})

        self.assertHTTPError(
            422,
            controller.update_match_record,
            1,
            {"participant_id": 2, "result": "draw"},
        )

    # Delete
    def test_delete(self):
        self.assertEqual(controller.delete_match_record(1), {"deleted": True, "id": 1})
        self.assertEqual(self.count(MatchRecord), 0)

    def test_delete_not_found(self):
        self.assertHTTPError(404, controller.delete_match_record, MISSING_ID)
