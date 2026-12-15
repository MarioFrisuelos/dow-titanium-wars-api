from typing import Any

from src.models.mission_participant import MissionParticipant


def mission_participant_to_dict(
    mission_participant: MissionParticipant,
) -> dict[str, Any]:
    """Convert a Mission Participant ORM object into JSON-compatible data."""

    return {
        "id": mission_participant.id,
        "mission_id": mission_participant.mission_id,
        "faction_id": mission_participant.faction_id,
        "team_number": mission_participant.team_number,
        "player_id": mission_participant.player_id,
    }
