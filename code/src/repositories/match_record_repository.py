from sqlalchemy import select
from sqlalchemy.orm import Session

from src.models.match_record import MatchRecord
from src.models.mission_participant import MissionParticipant
from src.repositories.base import BaseRepository


class MatchRecordRepository(BaseRepository[MatchRecord]):
    """Repository for MatchRecord database operations."""

    def __init__(self, session: Session) -> None:
        super().__init__(session, MatchRecord)

    def get_by_participant_id(
        self,
        participant_id: int,
    ) -> MatchRecord | None:
        """Find the match record of a participant, if any."""

        statement = select(MatchRecord).where(
            MatchRecord.participant_id == participant_id,
        )

        return self.session.scalar(statement)

    def get_by_mission_id(
        self,
        mission_id: int,
    ) -> list[MatchRecord]:
        """Retrieve the match records of all participants of a mission."""

        statement = (
            select(MatchRecord)
            .join(MissionParticipant)
            .where(MissionParticipant.mission_id == mission_id)
            .order_by(MatchRecord.id.asc())
        )

        return list(self.session.scalars(statement).all())

    def list_all(self) -> list[MatchRecord]:
        """Retrieve all records, ordered by ID."""
        statement = select(self.model).order_by(self.model.id)

        return list(self.session.scalars(statement).all())
