from dataclasses import dataclass
from datetime import datetime, timezone

from src.schemas.base_dto import BaseDTO


@dataclass(frozen=True)
class CampaignDTO(BaseDTO):
    name: str
    description: str | None = None
    start_at: datetime | None = None
    ends_at: datetime | None = None

    @classmethod
    def from_dict(cls, values: dict[str, object]) -> "CampaignDTO":
        """Validate and normalize campaign data."""

        name = values.get("name")

        if not isinstance(name, str):
            raise ValueError("Campaign name must be a string.")

        name = name.strip()

        if not name:
            raise ValueError("Campaign name cannot be empty.")

        if len(name) > 150:
            raise ValueError("Campaign name cannot exceed 150 characters.")

        description = values.get("description")

        if description is not None:
            if not isinstance(description, str):
                raise ValueError("Campaign description must be a string.")

            description = description.strip() or None

        def normalize_date(
            value: object,
            field_name: str,
        ) -> datetime | None:
            if value is None or value == "":
                return None

            if isinstance(value, str):
                try:
                    value = datetime.fromisoformat(value)
                except ValueError as error:
                    raise ValueError(f"Invalid {field_name} date.") from error

            if not isinstance(value, datetime):
                raise ValueError(f"{field_name} must be a datetime.")

            if value.tzinfo is None:
                return value.replace(tzinfo=timezone.utc)

            return value.astimezone(timezone.utc)

        start_at = normalize_date(
            values.get("start_at"),
            "start_at",
        )

        ends_at = normalize_date(
            values.get("ends_at"),
            "ends_at",
        )

        if start_at is not None and ends_at is not None and ends_at < start_at:
            raise ValueError("Campaign end date cannot be before start date.")

        return cls(
            name=name,
            description=description,
            start_at=start_at,
            ends_at=ends_at,
        )
