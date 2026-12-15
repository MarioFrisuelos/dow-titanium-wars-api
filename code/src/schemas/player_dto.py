import re
from dataclasses import dataclass

from src.schemas.base_dto import BaseDTO

NICKNAME_MAX_LENGTH = 100
EMAIL_MAX_LENGTH = 255

# Basic shape check: something@domain.tld, no spaces, one "@".
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def parse_optional_player_id(value: object) -> int | None:
    """Validate an optional player ID: None or a positive integer."""

    if value is None:
        return None

    if type(value) is not int or value < 1:
        raise ValueError("Player ID must be a positive integer.")

    return value


@dataclass(frozen=True)
class PlayerDTO(BaseDTO):
    nickname: str
    email: str | None = None
    preferred_faction_id: int | None = None
    is_active: bool = True

    @classmethod
    def from_dict(cls, values: dict[str, object]) -> "PlayerDTO":
        """Validate and normalise player input.

        id, uuid, created_at and updated_at are set by the server and are
        ignored here if sent.
        """

        nickname = values.get("nickname")

        if not isinstance(nickname, str):
            raise ValueError("Player nickname must be a string.")

        nickname = nickname.strip()

        if not nickname:
            raise ValueError("Player nickname cannot be empty.")

        if len(nickname) > NICKNAME_MAX_LENGTH:
            raise ValueError(
                f"Player nickname cannot exceed {NICKNAME_MAX_LENGTH} characters."
            )

        # Email is optional: missing or empty means no email.
        email = values.get("email")

        if email is not None:
            if not isinstance(email, str):
                raise ValueError("Player email must be a string.")

            email = email.strip().lower() or None

        if email is not None:
            if len(email) > EMAIL_MAX_LENGTH:
                raise ValueError(
                    f"Player email cannot exceed {EMAIL_MAX_LENGTH} characters."
                )

            if not EMAIL_PATTERN.match(email):
                raise ValueError("Player email is not a valid email address.")

        preferred_faction_id = values.get("preferred_faction_id")

        if preferred_faction_id is not None and (
            type(preferred_faction_id) is not int or preferred_faction_id < 1
        ):
            raise ValueError("Preferred faction ID must be a positive integer.")

        # Active is optional and defaults to True.
        is_active = values.get("is_active", True)

        if type(is_active) is not bool:
            raise ValueError("Player is_active must be true or false.")

        return cls(
            nickname=nickname,
            email=email,
            preferred_faction_id=preferred_faction_id,
            is_active=is_active,
        )
