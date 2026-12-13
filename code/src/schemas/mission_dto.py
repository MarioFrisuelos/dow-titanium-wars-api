from dataclasses import dataclass

from src.models.enums import EnvironmentType
from src.schemas.base_dto import BaseDTO


@dataclass(frozen=True)
class MissionDTO(BaseDTO):
    campaign_id: int
    name: str
    description_objective: str
    sequence_number: int
    environment_type: EnvironmentType

    @classmethod
    def from_dict(
        cls,
        values: dict[str, object],
    ) -> "MissionDTO":
        """Validate and normalize mission input."""

        campaign_id = values.get("campaign_id")

        if type(campaign_id) is not int or campaign_id < 1:
            raise ValueError("Campaign ID must be a positive integer.")

        name = values.get("name")

        if not isinstance(name, str) or not name.strip():
            raise ValueError("Mission name cannot be empty.")

        name = name.strip()

        if len(name) > 150:
            raise ValueError("Mission name cannot exceed 150 characters.")

        description = values.get("description_objective")

        if not isinstance(description, str) or not description.strip():
            raise ValueError("Mission objective cannot be empty.")

        sequence_number = values.get("sequence_number")

        if type(sequence_number) is not int or sequence_number < 1:
            raise ValueError("Sequence number must be a positive integer.")

        environment = values.get("environment_type")

        if isinstance(environment, str):
            try:
                environment = EnvironmentType(environment.strip().lower())
            except ValueError as error:
                raise ValueError("Invalid environment type.") from error

        if not isinstance(environment, EnvironmentType):
            raise ValueError("Invalid environment type.")

        return cls(
            campaign_id=campaign_id,
            name=name,
            description_objective=description.strip(),
            sequence_number=sequence_number,
            environment_type=environment,
        )
