from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.models.player import Player
from src.repositories.base import BaseRepository


class PlayerRepository(BaseRepository[Player]):
    """Persistence operations specific to players."""

    def __init__(self, session: Session) -> None:
        super().__init__(
            session=session,
            model=Player,
        )

    def get_by_uuid(
        self,
        player_uuid: UUID,
    ) -> Player | None:
        """Find a player using its public UUID."""
        statement = select(Player).where(Player.uuid == player_uuid)

        return self.session.scalar(statement)

    def get_by_nickname(
        self,
        nickname: str,
    ) -> Player | None:
        """Find a player by nickname, ignoring case (nicknames are unique).

        The comparison is done in Python with casefold(), because SQLite's
        lower() only folds ASCII letters.
        """
        wanted = nickname.strip().casefold()

        statement = select(Player).where(
            func.lower(Player.nickname) == nickname.strip().lower()
        )

        player = self.session.scalar(statement)

        if player is not None:
            return player

        # Fall back to a full comparison for non-ASCII nicknames.
        for candidate in self.session.scalars(select(Player)):
            if candidate.nickname.casefold() == wanted:
                return candidate

        return None

    def get_by_email(
        self,
        email: str,
    ) -> Player | None:
        """Find a player by email (stored lowercased)."""
        statement = select(Player).where(Player.email == email.strip().lower())

        return self.session.scalar(statement)

    def list_all(
        self,
        is_active: bool | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[Player]:
        """Retrieve players ordered by ID.

        is_active None returns active and retired players.
        limit None returns every row from offset on.
        """
        if limit is not None and limit < 1:
            raise ValueError("limit must be a positive integer")

        if offset < 0:
            raise ValueError("offset cannot be negative")

        statement = select(Player)

        if is_active is not None:
            statement = statement.where(Player.is_active == is_active)

        statement = statement.order_by(Player.id).offset(offset)

        if limit is not None:
            statement = statement.limit(limit)

        return list(self.session.scalars(statement).all())
