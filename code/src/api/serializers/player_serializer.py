from datetime import datetime, timezone
from typing import Any

from src.models.player import Player


def _utc_isoformat(value: datetime) -> str:
    # SQLite returns naive datetimes; they are stored in UTC.
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)

    return value.isoformat()


def player_to_dict(player: Player) -> dict[str, Any]:
    """Convert a Player ORM object into JSON-compatible data."""

    return {
        "id": player.id,
        "uuid": str(player.uuid),
        "nickname": player.nickname,
        "email": player.email,
        "preferred_faction_id": player.preferred_faction_id,
        "is_active": player.is_active,
        "created_at": _utc_isoformat(player.created_at),
        "updated_at": _utc_isoformat(player.updated_at),
    }
