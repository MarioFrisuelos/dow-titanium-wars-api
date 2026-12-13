from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.models.faction import Faction
from src.repositories.base import BaseRepository


class FactionRepository(BaseRepository[Faction]):
    """Persistence operations specific to factions."""

    def __init__(self, session: Session) -> None:
        super().__init__(
            session=session,
            model=Faction,
        )

    def get_by_uuid(
        self,
        faction_uuid: UUID,
    ) -> Faction | None:
        """Find a faction using its public UUID."""
        statement = select(Faction).where(Faction.uuid == faction_uuid)

        return self.session.scalar(statement)

    def get_by_name(
        self,
        name: str,
    ) -> Faction | None:
        """Find a faction by name, ignoring case (names are unique)."""
        statement = select(Faction).where(
            func.lower(Faction.name) == name.strip().lower()
        )

        return self.session.scalar(statement)

    def list_all(self) -> list[Faction]:
        """Retrieve all records, ordered by ID."""
        statement = select(self.model).order_by(self.model.id)

        return list(self.session.scalars(statement).all())
