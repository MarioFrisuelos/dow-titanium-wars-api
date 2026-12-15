from sqlalchemy import select
from sqlalchemy.orm import Session

from src.models.mission_participant import MissionParticipant
from src.repositories.base import BaseRepository


class MissionParticipantRepository(BaseRepository[MissionParticipant]):
    """Repository for MissionParticipant database operations."""

    def __init__(self, session: Session) -> None:
        super().__init__(session, MissionParticipant)

    def get_by_mission_id(
        self,
        mission_id: int,
    ) -> list[MissionParticipant]:
        """Retrieve all participants of a mission, ordered by ID."""

        statement = (
            select(MissionParticipant)
            .where(MissionParticipant.mission_id == mission_id)
            .order_by(MissionParticipant.id.asc())
        )

        return list(self.session.scalars(statement).all())

    def get_by_mission_and_faction(
        self,
        mission_id: int,
        faction_id: int,
    ) -> MissionParticipant | None:
        """Find the participant of a faction in a mission, if any."""

        statement = select(MissionParticipant).where(
            MissionParticipant.mission_id == mission_id,
            MissionParticipant.faction_id == faction_id,
        )

        return self.session.scalar(statement)

    def get_by_mission_and_player(
        self,
        mission_id: int,
        player_id: int,
    ) -> MissionParticipant | None:
        """Find the participant of a player in a mission, if any."""

        statement = select(MissionParticipant).where(
            MissionParticipant.mission_id == mission_id,
            MissionParticipant.player_id == player_id,
        )

        return self.session.scalar(statement)

    def list_all(self) -> list[MissionParticipant]:
        """Retrieve all records, ordered by ID."""
        statement = select(self.model).order_by(self.model.id)

        return list(self.session.scalars(statement).all())
