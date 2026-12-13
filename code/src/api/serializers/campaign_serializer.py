from typing import Any

from src.models.campaign import Campaign


def campaign_to_dict(campaign: Campaign) -> dict[str, Any]:
    """Convert a Campaign ORM object into JSON-compatible data."""

    return {
        "id": campaign.id,
        "uuid": str(campaign.uuid),
        "name": campaign.name,
        "description": campaign.description,
        "created_at": (
            campaign.created_at.isoformat() if campaign.created_at is not None else None
        ),
        "start_at": (
            campaign.start_at.isoformat() if campaign.start_at is not None else None
        ),
        "ends_at": (
            campaign.ends_at.isoformat() if campaign.ends_at is not None else None
        ),
    }
