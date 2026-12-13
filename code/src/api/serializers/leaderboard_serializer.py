from datetime import timezone
from typing import Any

from src.models.leaderboard import Leaderboard


def leaderboard_to_dict(
    position: int,
    entry: Leaderboard,
) -> dict[str, Any]:
    """Convert a ranked Leaderboard Entry ORM object into JSON-compatible data."""

    last_updated = entry.last_updated

    # SQLite returns naive datetimes; they are stored in UTC.
    if last_updated.tzinfo is None:
        last_updated = last_updated.replace(tzinfo=timezone.utc)

    return {
        "position": position,
        "id": entry.id,
        "faction_id": entry.faction_id,
        "faction": entry.faction.name,
        "total_wins": entry.total_wins,
        "total_losses": entry.total_losses,
        "win_rate": entry.win_rate,
        "loss_rate": entry.loss_rate,
        "last_updated": last_updated.isoformat(),
    }
