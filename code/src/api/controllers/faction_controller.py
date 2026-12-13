from typing import Any
from uuid import UUID

from fastapi import APIRouter, HTTPException, status

from src.api.dependencies import database_session
from src.api.serializers.faction_serializer import faction_to_dict
from src.services.faction_service import FactionService

router = APIRouter(
    prefix="/factions",
    tags=["Factions"],
)


@router.get("")
def list_factions() -> list[dict[str, Any]]:
    """Return all factions."""

    with database_session() as session:
        faction_service = FactionService(session)

        factions = faction_service.list_all()

        result = [faction_to_dict(faction) for faction in factions]

    return result


@router.get("/{faction_uuid}")
def get_faction(
    faction_uuid: UUID,
) -> dict[str, Any]:
    """Retrieve a faction by UUID."""

    with database_session() as session:
        faction_service = FactionService(session)

        faction = faction_service.get(faction_uuid)

        if faction is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Faction not found.",
            )

        result = faction_to_dict(faction)

    return result
