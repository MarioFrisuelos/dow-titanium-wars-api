from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from src.models.enums import MatchResult
from src.models.leaderboard import Leaderboard
from src.models.match_record import MatchRecord
from src.models.mission_participant import MissionParticipant
from src.repositories.base import BaseRepository


class LeaderboardRepository(BaseRepository[Leaderboard]):
    """Repository for Leaderboard database operations."""

    def __init__(self, session: Session) -> None:
        super().__init__(session, Leaderboard)

    def get_by_faction_id(
        self,
        faction_id: int,
    ) -> Leaderboard | None:
        """Find the leaderboard row of a faction, if any."""

        statement = select(Leaderboard).where(
            Leaderboard.faction_id == faction_id,
        )

        return self.session.scalar(statement)

    def count_results(
        self,
        faction_id: int,
    ) -> dict[MatchResult, int]:
        """Count the match records of a faction, grouped by result.

        Results the faction has no records for are counted as 0.
        """

        statement = (
            select(MatchRecord.result, func.count(MatchRecord.id))
            .join(MissionParticipant)
            .where(MissionParticipant.faction_id == faction_id)
            .group_by(MatchRecord.result)
        )

        counts = {result: 0 for result in MatchResult}

        for result, count in self.session.execute(statement):
            counts[result] = count

        return counts

    def list_all(self) -> list[Leaderboard]:
        """Retrieve all records, ordered by ID, with their faction.

        The faction is loaded in the same query, because the ranking
        and the listings use its name for every row.
        """
        statement = (
            select(self.model)
            .options(joinedload(Leaderboard.faction))
            .order_by(self.model.id)
        )

        return list(self.session.scalars(statement).all())
