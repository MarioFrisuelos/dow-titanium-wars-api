from datetime import datetime, timezone

from sqlalchemy.orm import Session

from src.models.match_record import MatchRecord
from src.repositories.match_record_repository import MatchRecordRepository
from src.repositories.mission_participant_repository import (
    MissionParticipantRepository,
)
from src.repositories.mission_repository import MissionRepository
from src.schemas.match_record_dto import MatchRecordDTO
from src.services.crud_actions import CRUDActions
from src.services.leaderboard_service import LeaderboardService


class MatchRecordService(CRUDActions[MatchRecordDTO, MatchRecord]):
    """Business operations for the result of a participant in a mission."""

    def __init__(self, session: Session) -> None:
        self.repository = MatchRecordRepository(session)
        self.participant_repository = MissionParticipantRepository(session)
        self.mission_repository = MissionRepository(session)
        self.leaderboard_service = LeaderboardService(session)

    def _validate_references(
        self,
        data: MatchRecordDTO,
        match_record_id: int | None = None,
    ) -> int | None:
        """Check the participant exists and has no other match record, and
        that the player, if given, is the participant's player.

        match_record_id is the record being updated, so it does not
        count as a duplicate of itself.
        Returns the player ID to store: the participant's player.
        """

        participant = self.participant_repository.get_by_id(data.participant_id)

        if participant is None:
            raise ValueError(
                f"Participant with ID {data.participant_id} does not exist."
            )

        # The participant was checked when its player was linked, so the
        # player exists; a player retired since then keeps its records.
        if data.player_id is not None and data.player_id != participant.player_id:
            raise ValueError(
                f"Player with ID {data.player_id} is not the player of "
                f"participant {data.participant_id}."
            )

        existing = self.repository.get_by_participant_id(data.participant_id)

        if existing is not None and existing.id != match_record_id:
            raise ValueError(
                f"Participant with ID {data.participant_id} "
                "already has a match record."
            )

        return participant.player_id

    def create(self, data: MatchRecordDTO) -> MatchRecord:
        """Record the result of an existing participant.

        When no time is given, the current UTC time is used.
        The leaderboard row of the participant's faction is updated in
        the same transaction.
        """

        player_id = self._validate_references(data)

        match_record = MatchRecord(
            participant_id=data.participant_id,
            result=data.result,
            recorded_at=data.recorded_at or datetime.now(timezone.utc),
            player_id=player_id,
        )

        match_record = self.repository.add(match_record)

        participant = self.participant_repository.get_by_id(data.participant_id)
        self.leaderboard_service.record_result(participant.faction_id)

        return match_record

    def list_all(self) -> list[MatchRecord]:
        """Retrieve all match records across all missions."""

        return self.repository.list_all()

    def list_by_mission(self, mission_id: int) -> list[MatchRecord]:
        """Retrieve the match records of an existing mission."""

        if self.mission_repository.get_by_id(mission_id) is None:
            raise ValueError(f"Mission with ID {mission_id} does not exist.")

        return self.repository.get_by_mission_id(mission_id)

    def list_by_participant(self, participant_id: int) -> list[MatchRecord]:
        """Retrieve the match record of an existing participant, as a list."""

        if self.participant_repository.get_by_id(participant_id) is None:
            raise ValueError(f"Participant with ID {participant_id} does not exist.")

        match_record = self.repository.get_by_participant_id(participant_id)

        return [match_record] if match_record is not None else []

    def get(self, match_record_id: int) -> MatchRecord | None:
        """Retrieve a match record using its database ID."""

        return self.repository.get_by_id(match_record_id)

    def update(
        self,
        match_record_id: int,
        data: MatchRecordDTO,
    ) -> MatchRecord | None:
        """Replace the participant and result of a match record.

        When no time is given, the existing recorded time is kept.
        Returns None when the match record does not exist.
        """

        match_record = self.repository.get_by_id(match_record_id)

        if match_record is None:
            return None

        player_id = self._validate_references(
            data,
            match_record_id=match_record_id,
        )

        match_record.participant_id = data.participant_id
        match_record.result = data.result
        match_record.player_id = player_id

        if data.recorded_at is not None:
            match_record.recorded_at = data.recorded_at

        return self.repository.update(match_record)

    def delete(self, match_record_id: int) -> bool:
        """Delete a match record. It has no dependents.

        Returns True when deleted, False when not found.
        """

        match_record = self.repository.get_by_id(match_record_id)

        if match_record is None:
            return False

        self.repository.delete(match_record)

        return True
