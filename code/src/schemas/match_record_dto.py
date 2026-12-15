from dataclasses import dataclass
from datetime import datetime, timezone

from src.models.enums import MatchResult
from src.schemas.base_dto import BaseDTO
from src.schemas.player_dto import parse_optional_player_id

RESULT_VALUES = ", ".join(result.value for result in MatchResult)


@dataclass(frozen=True)
class MatchRecordDTO(BaseDTO):
    participant_id: int
    result: MatchResult
    recorded_at: datetime | None = None
    player_id: int | None = None

    @classmethod
    def from_dict(
        cls,
        values: dict[str, object],
    ) -> "MatchRecordDTO":
        """Validate and normalise match record input."""

        participant_id = values.get("participant_id")

        if type(participant_id) is not int or participant_id < 1:
            raise ValueError("Participant ID must be a positive integer.")

        result = values.get("result")

        try:
            result = MatchResult(result)
        except (ValueError, TypeError):
            raise ValueError(f"Result must be one of: {RESULT_VALUES}.") from None

        # Recorded at is optional: None lets the service decide the time.
        recorded_at = values.get("recorded_at")

        if recorded_at is not None:
            if not isinstance(recorded_at, str):
                raise ValueError("Recorded at must be an ISO 8601 date and time.")

            try:
                recorded_at = datetime.fromisoformat(recorded_at)
            except ValueError:
                raise ValueError(
                    "Recorded at must be an ISO 8601 date and time."
                ) from None

            # Naive times are taken as UTC; others are converted to UTC,
            # because SQLite stores the time without its offset.
            if recorded_at.tzinfo is None:
                recorded_at = recorded_at.replace(tzinfo=timezone.utc)
            else:
                recorded_at = recorded_at.astimezone(timezone.utc)

        # Player is optional: None takes the participant's player.
        player_id = parse_optional_player_id(values.get("player_id"))

        return cls(
            participant_id=participant_id,
            result=result,
            recorded_at=recorded_at,
            player_id=player_id,
        )
