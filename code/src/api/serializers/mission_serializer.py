from typing import Any

from src.models.mission import Mission


def mission_to_dict(mission: Mission) -> dict[str, Any]:
    """Convert a Mission ORM object into JSON-compatible data."""

    return {
        "id": mission.id,
        "campaign_id": mission.campaign_id,
        "name": mission.name,
        "description_objective": mission.description_objective,
        "sequence_number": mission.sequence_number,
        "environment_type": mission.environment_type.value,
        "status": mission.status.value,
        "outcome_description": mission.outcome_description,
    }
