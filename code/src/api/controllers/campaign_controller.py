from typing import Any
from uuid import UUID

from fastapi import APIRouter, Body, HTTPException, status

from src.api.dependencies import database_session
from src.api.serializers.campaign_serializer import campaign_to_dict
from src.schemas.campaign_dto import CampaignDTO
from src.services.campaign_service import CampaignService

router = APIRouter(
    prefix="/campaigns",
    tags=["Campaigns"],
)


def __validate_campaign_data(
    payload: dict[str, Any],
) -> CampaignDTO:
    """Convert a JSON request body into a validated CampaignDTO."""

    try:
        return CampaignDTO.from_dict(payload)

    except (ValueError, TypeError) as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(error),
        ) from error


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
)
def create_campaign(
    payload: dict[str, Any] = Body(...),
) -> dict[str, Any]:
    """Create a new campaign."""

    campaign_dto = __validate_campaign_data(payload)

    with database_session() as session:
        campaign_service = CampaignService(session)

        new_campaign = campaign_service.create(campaign_dto)

        result = campaign_to_dict(new_campaign)

    return result


@router.get("")
def list_campaigns() -> list[dict[str, Any]]:
    """Return all campaigns."""

    with database_session() as session:
        campaign_service = CampaignService(session)

        campaigns = campaign_service.list_all()

        result = [campaign_to_dict(campaign) for campaign in campaigns]

    return result


@router.get("/{campaign_uuid}")
def get_campaign(
    campaign_uuid: UUID,
) -> dict[str, Any]:
    """Retrieve a campaign by UUID."""

    with database_session() as session:
        campaign_service = CampaignService(session)

        campaign = campaign_service.get(campaign_uuid)

        if campaign is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Campaign not found.",
            )

        result = campaign_to_dict(campaign)

    return result


@router.put("/{campaign_uuid}")
def update_campaign(
    campaign_uuid: UUID,
    payload: dict[str, Any] = Body(...),
) -> dict[str, Any]:
    """Replace editable campaign fields."""

    campaign_dto = __validate_campaign_data(payload)

    with database_session() as session:
        campaign_service = CampaignService(session)

        updated_campaign = campaign_service.update(
            campaign_uuid,
            campaign_dto,
        )

        if updated_campaign is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Campaign not found.",
            )

        result = campaign_to_dict(updated_campaign)

    return result


@router.delete("/{campaign_uuid}")
def delete_campaign(
    campaign_uuid: UUID,
) -> dict[str, Any]:
    """Delete an existing campaign."""

    with database_session() as session:
        campaign_service = CampaignService(session)

        deleted = campaign_service.delete(campaign_uuid)

        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Campaign not found.",
            )

    return {
        "deleted": True,
        "uuid": str(campaign_uuid),
    }
