from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.models.campaign import Campaign
from src.repositories.base import BaseRepository


class CampaignRepository(BaseRepository[Campaign]):
    """Persistence operations specific to campaigns."""

    def __init__(self, session: Session) -> None:
        super().__init__(
            session=session,
            model=Campaign,
        )

    def get_by_uuid(
        self,
        campaign_uuid: UUID,
    ) -> Campaign | None:
        """Find a campaign using its public UUID."""
        statement = select(Campaign).where(Campaign.uuid == campaign_uuid)

        return self.session.scalar(statement)

    def get_by_name(
        self,
        name: str,
    ) -> list[Campaign]:
        """Find campaigns matching a name exactly."""

        statement = select(Campaign).where(Campaign.name == name).order_by(Campaign.id)

        return list(self.session.scalars(statement).all())

    def get_by_campaign_status(
        self,
        has_started: bool,
    ) -> list[Campaign]:
        """Find campaigns by whether they have a start date."""
        if has_started:
            statement = select(Campaign).where(Campaign.start_at.is_not(None))
        else:
            statement = select(Campaign).where(Campaign.start_at.is_(None))

        statement = statement.order_by(Campaign.id)

        return list(self.session.scalars(statement).all())

    def list_all(self) -> list[Campaign]:
        """Retrieve all records, ordered by ID."""
        statement = select(self.model).order_by(self.model.id)

        return list(self.session.scalars(statement).all())
