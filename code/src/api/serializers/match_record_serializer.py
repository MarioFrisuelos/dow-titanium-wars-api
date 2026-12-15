from datetime import timezone
from typing import Any

from src.models.match_record import MatchRecord


def match_record_to_dict(
    match_record: MatchRecord,
) -> dict[str, Any]:
    """Convert a Match Record ORM object into JSON-compatible data."""

    recorded_at = match_record.recorded_at

    # SQLite returns naive datetimes; they are stored in UTC.
    if recorded_at.tzinfo is None:
        recorded_at = recorded_at.replace(tzinfo=timezone.utc)

    return {
        "id": match_record.id,
        "participant_id": match_record.participant_id,
        "result": match_record.result.value,
        "recorded_at": recorded_at.isoformat(),
        "player_id": match_record.player_id,
    }
