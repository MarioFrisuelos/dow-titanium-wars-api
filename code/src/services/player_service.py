from datetime import datetime, timezone

from sqlalchemy.orm import Session

from src.models.player import Player
from src.repositories.faction_repository import FactionRepository
from src.repositories.player_repository import PlayerRepository
from src.schemas.player_dto import PlayerDTO
from src.services.crud_actions import CRUDActions


def require_active_player(
    player_repository: PlayerRepository,
    player_id: int,
) -> Player:
    """Return an existing, active player or raise ValueError.

    Used by the services that link records to a player.
    """

    player = player_repository.get_by_id(player_id)

    if player is None:
        raise ValueError(f"Player with ID {player_id} does not exist.")

    if not player.is_active:
        raise ValueError(f"Player with ID {player_id} is retired (not active).")

    return player


class PlayerService(CRUDActions[PlayerDTO, Player]):
    """Business operations for players.

    Players are never removed: delete retires them (is_active False),
    so missions and match records keep who played them.
    """

    def __init__(self, session: Session) -> None:
        self.repository = PlayerRepository(session)
        self.faction_repository = FactionRepository(session)

    def _validate(
        self,
        data: PlayerDTO,
        player_id: int | None = None,
    ) -> None:
        """Check unique nickname and email, and that the faction exists.

        player_id is the player being updated, so it does not count as a
        duplicate of itself.
        """

        existing = self.repository.get_by_nickname(data.nickname)

        if existing is not None and existing.id != player_id:
            raise ValueError(f"Nickname '{data.nickname}' is already taken.")

        if data.email is not None:
            existing = self.repository.get_by_email(data.email)

            if existing is not None and existing.id != player_id:
                raise ValueError(f"Email '{data.email}' is already in use.")

        if (
            data.preferred_faction_id is not None
            and self.faction_repository.get_by_id(data.preferred_faction_id) is None
        ):
            raise ValueError(
                f"Faction with ID {data.preferred_faction_id} does not exist."
            )

    def create(self, data: PlayerDTO) -> Player:
        """Create a player. created_at and updated_at are the same UTC time."""

        self._validate(data)

        now = datetime.now(timezone.utc)

        player = Player(
            nickname=data.nickname,
            email=data.email,
            preferred_faction_id=data.preferred_faction_id,
            is_active=data.is_active,
            created_at=now,
            updated_at=now,
        )

        return self.repository.add(player)

    def list_all(
        self,
        is_active: bool | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[Player]:
        """Retrieve players by ID, optionally only active or retired ones."""

        return self.repository.list_all(
            is_active=is_active,
            limit=limit,
            offset=offset,
        )

    def get(self, player_id: int) -> Player | None:
        """Retrieve a player using its database ID."""

        return self.repository.get_by_id(player_id)

    def update(
        self,
        player_id: int,
        data: PlayerDTO,
    ) -> Player | None:
        """Replace all editable fields of a player.

        id, uuid and created_at are kept. updated_at is set to now.
        Returns None when the player does not exist.
        """

        player = self.repository.get_by_id(player_id)

        if player is None:
            return None

        self._validate(data, player_id=player_id)

        player.nickname = data.nickname
        player.email = data.email
        player.preferred_faction_id = data.preferred_faction_id
        player.is_active = data.is_active
        player.updated_at = datetime.now(timezone.utc)

        return self.repository.update(player)

    def delete(self, player_id: int) -> bool:
        """Retire a player: is_active becomes False. The row is kept.

        Returns True when found (also if already retired), False when not.
        """

        player = self.repository.get_by_id(player_id)

        if player is None:
            return False

        if player.is_active:
            player.is_active = False
            player.updated_at = datetime.now(timezone.utc)
            self.repository.update(player)

        return True
