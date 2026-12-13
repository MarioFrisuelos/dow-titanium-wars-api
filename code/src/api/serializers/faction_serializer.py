from typing import Any

from src.models.faction import Faction


def faction_to_dict(faction: Faction) -> dict[str, Any]:
    """Convert a Faction ORM object into JSON-compatible data."""

    return {
        "id": faction.id,
        "uuid": str(faction.uuid),
        "name": faction.name,
        "description": faction.description,
        "alignment": faction.alignment.value,
    }
