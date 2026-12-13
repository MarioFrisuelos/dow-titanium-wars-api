from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.models.mission import Mission
from src.repositories.base import BaseRepository


class MissionRepository(BaseRepository[Mission]):
    """Repository for Mission database operations."""

    def __init__(self, session: Session) -> None:
        super().__init__(session, Mission)

    def get_by_id(self, mission_id: int) -> Mission | None:
        """Retrieve a mission using its primary key."""

        return self.session.get(Mission, mission_id)

    def get_by_campaign_id(
        self,
        campaign_id: int,
    ) -> list[Mission]:
        """Retrieve all missions belonging to a campaign.

        Missions are sorted by sequence number and then ID.
        Multiple missions can share the same sequence number
        to represent alternative campaign branches.
        """

        statement = (
            select(Mission)
            .where(Mission.campaign_id == campaign_id)
            .order_by(
                Mission.sequence_number.asc(),
                Mission.id.asc(),
            )
        )

        return list(self.session.scalars(statement).all())

    def get_by_campaign_and_sequence(
        self,
        campaign_id: int,
        sequence_number: int,
    ) -> list[Mission]:
        """Retrieve all mission branches at a given sequence."""

        statement = (
            select(Mission)
            .where(
                Mission.campaign_id == campaign_id,
                Mission.sequence_number == sequence_number,
            )
            .order_by(Mission.id.asc())
        )

        return list(self.session.scalars(statement).all())

    def count_by_campaign_id(
        self,
        campaign_id: int,
    ) -> int:
        """Count all missions belonging to a campaign."""

        statement = select(func.count(Mission.id)).where(
            Mission.campaign_id == campaign_id
        )

        return self.session.scalar(statement) or 0

    def list_all(self) -> list[Mission]:
        """Retrieve all records, ordered by ID."""
        statement = select(self.model).order_by(self.model.id)

        return list(self.session.scalars(statement).all())
