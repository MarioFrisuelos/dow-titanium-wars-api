"""Integration tests for the leaderboard API controller.

The controller function runs against an isolated SQLite database.

Run from code/ with:
    python -m unittest tests.integration.test_leaderboard_api -v
"""

from src.api.controllers import leaderboard_controller as controller
from src.models import Leaderboard
from src.models.enums import MatchResult
from tests.helpers.leaderboard_case import ORKS, LeaderboardTestCase


class LeaderboardAPITest(LeaderboardTestCase):
    """Call the controller function the route is bound to.

    FastAPI's TestClient needs httpx, which is not a project dependency.
    """

    def test_only_the_list_route_is_registered(self):
        from src.api.app import app

        paths = app.openapi()["paths"]
        routes = {
            (method.upper(), path)
            for path, operations in paths.items()
            for method in operations
            if path.startswith("/api/v1/leaderboard")
        }

        self.assertEqual(routes, {("GET", "/api/v1/leaderboard")})

    def test_list(self):
        self.record(ORKS, MatchResult.VICTORY)

        result = controller.list_leaderboard()

        self.assertEqual(
            [(item["position"], item["faction"]) for item in result],
            [(1, "Orks"), (2, "Eldar"), (3, "Space Marines")],
        )

        first = dict(result[0])
        last_updated = first.pop("last_updated")

        self.assertEqual(
            first,
            {
                "position": 1,
                "id": 2,
                "faction_id": 2,
                "faction": "Orks",
                "total_wins": 1,
                "total_losses": 0,
                "win_rate": 100.0,
                "loss_rate": 0.0,
            },
        )
        self.assertTrue(last_updated.endswith("+00:00"))

    def test_initial_values(self):
        result = controller.list_leaderboard()

        self.assertEqual(len(result), 3)

        for item in result:
            with self.subTest(faction=item["faction"]):
                self.assertEqual(
                    (
                        item["total_wins"],
                        item["total_losses"],
                        item["win_rate"],
                        item["loss_rate"],
                    ),
                    (0, 0, 0.0, 0.0),
                )

    def test_empty(self):
        with self.db_client.session() as session:
            session.query(Leaderboard).delete()

        self.assertEqual(controller.list_leaderboard(), [])
