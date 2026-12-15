from dataclasses import dataclass

from src.schemas.base_dto import BaseDTO
from src.schemas.player_dto import parse_optional_player_id


@dataclass(frozen=True)
class MissionParticipantDTO(BaseDTO):
    mission_id: int
    faction_id: int
    team_number: int | None
    player_id: int | None = None

    @classmethod
    def from_dict(
        cls,
        values: dict[str, object],
    ) -> "MissionParticipantDTO":
        """Validate and normalise mission participant input."""

        mission_id = values.get("mission_id")

        if type(mission_id) is not int or mission_id < 1:
            raise ValueError("Mission ID must be a positive integer.")

        faction_id = values.get("faction_id")

        if type(faction_id) is not int or faction_id < 1:
            raise ValueError("Faction ID must be a positive integer.")

        # Team number is optional: None means no team assigned.
        team_number = values.get("team_number")

        if team_number is not None and (
            type(team_number) is not int or team_number < 1
        ):
            raise ValueError("Team number must be a positive integer.")

        # Player is optional: None means no player linked.
        player_id = parse_optional_player_id(values.get("player_id"))

        return cls(
            mission_id=mission_id,
            faction_id=faction_id,
            team_number=team_number,
            player_id=player_id,
        )
