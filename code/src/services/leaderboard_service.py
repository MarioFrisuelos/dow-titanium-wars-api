from collections.abc import Sequence
from datetime import datetime, timezone
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy.orm import Session

from src.models.enums import MatchResult
from src.models.leaderboard import Leaderboard
from src.repositories.faction_repository import FactionRepository
from src.repositories.leaderboard_repository import LeaderboardRepository


def calculate_rate(count: int, played: int) -> float:
    """Return count as a percentage of played, rounded to 2 decimals.

    Returns 0.0 when no matches were played, so it never divides by zero.
    Halves round up (3.125 -> 3.13), which round() would not do.
    """

    if played == 0:
        return 0.0

    rate = Decimal(count) * 100 / Decimal(played)

    return float(rate.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def rank_entries(
    entries: Sequence[Leaderboard],
) -> list[tuple[int, Leaderboard]]:
    """Sort entries into ranking order and number them from 1.

    Order: win rate descending, then total wins descending,
    then faction name A to Z. The position is not stored.
    """

    ordered = sorted(
        entries,
        key=lambda entry: (
            -entry.win_rate,
            -entry.total_wins,
            entry.faction.name.lower(),
        ),
    )

    return list(enumerate(ordered, start=1))


class LeaderboardService:
    """Ranking of factions, based on their match records.

    There is no create, update or delete: rows come from the leaderboard
    fixtures and change only through record_result().
    """

    def __init__(self, session: Session) -> None:
        self.repository = LeaderboardRepository(session)
        self.faction_repository = FactionRepository(session)

    def record_result(self, faction_id: int) -> Leaderboard:
        """Recalculate the leaderboard row of a faction from its match records.

        Draws count as played but are neither a win nor a loss.
        Raises ValueError when the faction or its row does not exist.
        """

        faction = self.faction_repository.get_by_id(faction_id)

        if faction is None:
            raise ValueError(f"Faction with ID {faction_id} does not exist.")

        entry = self.repository.get_by_faction_id(faction_id)

        if entry is None:
            raise ValueError(
                f"Faction '{faction.name}' has no leaderboard entry. "
                "Run seed_leaderboard.sh."
            )

        counts = self.repository.count_results(faction_id)

        wins = counts[MatchResult.VICTORY]
        losses = counts[MatchResult.DEFEAT]
        played = wins + losses + counts[MatchResult.DRAW]

        entry.total_wins = wins
        entry.total_losses = losses
        entry.win_rate = calculate_rate(wins, played)
        entry.loss_rate = calculate_rate(losses, played)
        entry.last_updated = datetime.now(timezone.utc)

        return self.repository.update(entry)

    def list_ranking(self) -> list[tuple[int, Leaderboard]]:
        """Retrieve all leaderboard rows in ranking order, with positions."""

        return rank_entries(self.repository.list_all())
