from sqlalchemy.orm import Session

from src.models.mission_participant import MissionParticipant
from src.repositories.faction_repository import FactionRepository
from src.repositories.mission_participant_repository import (
    MissionParticipantRepository,
)
from src.repositories.mission_repository import MissionRepository
from src.repositories.player_repository import PlayerRepository
from src.schemas.mission_participant_dto import MissionParticipantDTO
from src.services.crud_actions import CRUDActions
from src.services.player_service import require_active_player


class MissionParticipantService(
    CRUDActions[MissionParticipantDTO, MissionParticipant]
):
    """Business operations for the factions taking part in a mission."""

    def __init__(self, session: Session) -> None:
        self.repository = MissionParticipantRepository(session)
        self.mission_repository = MissionRepository(session)
        self.faction_repository = FactionRepository(session)
        self.player_repository = PlayerRepository(session)

    def _validate_references(
        self,
        data: MissionParticipantDTO,
        participant_id: int | None = None,
    ) -> None:
        """Check the mission, faction and player exist, and that neither the
        faction nor the player is repeated in the mission.

        A retired player cannot be linked, unless the participant being
        updated already has that player.

        participant_id is the participant being updated, so it does not
        count as a duplicate of itself.
        """

        if self.mission_repository.get_by_id(data.mission_id) is None:
            raise ValueError(f"Mission with ID {data.mission_id} does not exist.")

        if self.faction_repository.get_by_id(data.faction_id) is None:
            raise ValueError(f"Faction with ID {data.faction_id} does not exist.")

        existing = self.repository.get_by_mission_and_faction(
            data.mission_id,
            data.faction_id,
        )

        if existing is not None and existing.id != participant_id:
            raise ValueError(
                f"Faction with ID {data.faction_id} already takes part "
                f"in mission {data.mission_id}."
            )

        if data.player_id is None:
            return

        current = (
            self.repository.get_by_id(participant_id)
            if participant_id is not None
            else None
        )

        if current is not None and current.player_id == data.player_id:
            if self.player_repository.get_by_id(data.player_id) is None:
                raise ValueError(f"Player with ID {data.player_id} does not exist.")
        else:
            require_active_player(self.player_repository, data.player_id)

        existing = self.repository.get_by_mission_and_player(
            data.mission_id,
            data.player_id,
        )

        if existing is not None and existing.id != participant_id:
            raise ValueError(
                f"Player with ID {data.player_id} already takes part "
                f"in mission {data.mission_id}."
            )

    def create(self, data: MissionParticipantDTO) -> MissionParticipant:
        """Add a faction to an existing mission."""

        self._validate_references(data)

        participant = MissionParticipant(
            mission_id=data.mission_id,
            faction_id=data.faction_id,
            team_number=data.team_number,
            player_id=data.player_id,
        )

        return self.repository.add(participant)

    def list_all(self) -> list[MissionParticipant]:
        """Retrieve all participants across all missions."""

        return self.repository.list_all()

    def list_by_mission(self, mission_id: int) -> list[MissionParticipant]:
        """Retrieve the participants of an existing mission."""

        if self.mission_repository.get_by_id(mission_id) is None:
            raise ValueError(f"Mission with ID {mission_id} does not exist.")

        return self.repository.get_by_mission_id(mission_id)

    def get(self, participant_id: int) -> MissionParticipant | None:
        """Retrieve a participant using its database ID."""

        return self.repository.get_by_id(participant_id)

    def update(
        self,
        participant_id: int,
        data: MissionParticipantDTO,
    ) -> MissionParticipant | None:
        """Replace all editable fields of a participant.

        Returns None when the participant does not exist.
        """

        participant = self.repository.get_by_id(participant_id)

        if participant is None:
            return None

        self._validate_references(data, participant_id=participant_id)

        participant.mission_id = data.mission_id
        participant.faction_id = data.faction_id
        participant.team_number = data.team_number
        participant.player_id = data.player_id

        # A match record always has its participant's player.
        if participant.match_record is not None:
            participant.match_record.player_id = data.player_id

        return self.repository.update(participant)

    def delete(self, participant_id: int) -> bool:
        """Delete a participant and its match record.

        Returns True when deleted, False when not found.
        """

        participant = self.repository.get_by_id(participant_id)

        if participant is None:
            return False

        self.repository.delete(participant)

        return True
