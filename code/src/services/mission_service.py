from sqlalchemy.orm import Session

from src.models.enums import MissionStatus
from src.models.mission import Mission
from src.repositories.campaign_repository import CampaignRepository
from src.repositories.mission_repository import MissionRepository
from src.schemas.mission_dto import MissionDTO


class MissionService:
    """Business operations for campaign missions."""

    def __init__(self, session: Session) -> None:
        self.repository = MissionRepository(session)
        self.campaign_repository = CampaignRepository(session)

    def create(self, data: MissionDTO) -> Mission:
        """Create a mission associated with an existing campaign.

        Multiple missions may share the same sequence_number
        to support branching campaign storylines.
        """

        # Verify that the parent campaign exists.
        campaign = self.campaign_repository.get_by_id(data.campaign_id)

        if campaign is None:
            raise ValueError(f"Campaign with ID {data.campaign_id} does not exist.")

        mission = Mission(
            campaign_id=data.campaign_id,
            name=data.name,
            description_objective=data.description_objective,
            sequence_number=data.sequence_number,
            environment_type=data.environment_type,
            status=MissionStatus.PENDING,
            outcome_description=None,
        )

        return self.repository.add(mission)

    def get_by_id(self, mission_id: int) -> Mission | None:
        """Retrieve a mission using its database ID."""

        return self.repository.get_by_id(mission_id)

    def list_all(self) -> list[Mission]:
        """Retrieve all missions across all campaigns."""

        return self.repository.list_all()

    def list_by_campaign(
        self,
        campaign_id: int,
    ) -> list[Mission]:
        """Retrieve all missions belonging to a campaign."""

        return self.repository.get_by_campaign_id(campaign_id)

    def list_by_sequence(
        self,
        campaign_id: int,
        sequence_number: int,
    ) -> list[Mission]:
        """Retrieve alternative missions at a given sequence."""

        if sequence_number < 1:
            raise ValueError("Sequence number must be greater than zero.")

        return self.repository.get_by_campaign_and_sequence(
            campaign_id,
            sequence_number,
        )

    def count_by_campaign(
        self,
        campaign_id: int,
    ) -> int:
        """Count missions belonging to a campaign."""

        return self.repository.count_by_campaign_id(campaign_id)

    def update(
        self,
        mission_id: int,
        data: MissionDTO,
    ) -> Mission | None:
        """Update an existing mission.

        Updates editable mission fields while preserving
        the mission ID, status and recorded outcome.
        """

        mission = self.repository.get_by_id(mission_id)

        if mission is None:
            return None

        # Check the campaign exists before assigning its ID.
        campaign = self.campaign_repository.get_by_id(data.campaign_id)

        if campaign is None:
            raise ValueError(f"Campaign with ID {data.campaign_id} does not exist.")

        mission.campaign_id = data.campaign_id
        mission.name = data.name
        mission.description_objective = data.description_objective
        mission.sequence_number = data.sequence_number
        mission.environment_type = data.environment_type

        return self.repository.update(mission)

    def delete(self, mission_id: int) -> bool:
        """Delete a mission by ID.

        Returns True when deleted, False when not found.
        """

        mission = self.repository.get_by_id(mission_id)

        if mission is None:
            return False

        self.repository.delete(mission)

        return True
