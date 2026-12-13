from uuid import UUID

from sqlalchemy.orm import Session

from src.models.campaign import Campaign
from src.repositories.campaign_repository import CampaignRepository
from src.schemas.campaign_dto import CampaignDTO
from src.services.crud_actions import CRUDActions


class CampaignService(CRUDActions[CampaignDTO, Campaign]):

    def __init__(self, session: Session) -> None:
        self.repository = CampaignRepository(session)

    def create(self, data: CampaignDTO) -> Campaign:
        campaign = Campaign(
            name=data.name,
            description=data.description,
            start_at=data.start_at,
            ends_at=data.ends_at,
        )

        return self.repository.add(campaign)

    def list_all(self) -> list[Campaign]:
        """Retrieve all campaigns."""
        return self.repository.list_all()

    def get(self, campaign_uuid: UUID) -> Campaign | None:
        """Retrieve a campaign by its UUID."""
        return self.repository.get_by_uuid(campaign_uuid)

    def update(
        self,
        campaign_uuid: UUID,
        data: CampaignDTO,
    ) -> Campaign | None:
        """Update an existing campaign."""
        campaign = self.repository.get_by_uuid(campaign_uuid)

        if campaign is None:
            return None

        campaign.name = data.name
        campaign.description = data.description
        campaign.start_at = data.start_at
        campaign.ends_at = data.ends_at

        return self.repository.update(campaign)

    def delete(self, campaign_uuid: UUID) -> bool:
        """
        Delete a campaign by UUID.
        Returns True if deleted, False if not found.
        """
        campaign = self.repository.get_by_uuid(campaign_uuid)

        if campaign is None:
            return False

        self.repository.delete(campaign)

        return True
