from typing import Any

from fastapi import APIRouter

from src.api.dependencies import database_session
from src.api.serializers.leaderboard_serializer import leaderboard_to_dict
from src.services.leaderboard_service import LeaderboardService

router = APIRouter(
    prefix="/leaderboard",
    tags=["Leaderboard"],
)


@router.get("")
def list_leaderboard() -> list[dict[str, Any]]:
    """Return all leaderboard entries in ranking order, with their position."""

    with database_session() as session:
        leaderboard_service = LeaderboardService(session)

        ranking = leaderboard_service.list_ranking()

        result = [
            leaderboard_to_dict(position, entry)
            for position, entry in ranking
        ]

    return result
