from uuid import UUID

from sqlalchemy.orm import Session

from src.models.faction import Faction
from src.repositories.faction_repository import FactionRepository
from src.schemas.faction_dto import FactionDTO
from src.services.crud_actions import CRUDActions


class FactionService(CRUDActions[FactionDTO, Faction]):
    """
        Read-only faction operations. 
        REMEMBER: Factions are managed through the seeds.
    """

    def __init__(self, session: Session) -> None:
        self.repository = FactionRepository(session)

    def create(self, data: FactionDTO) -> Faction:
        raise NotImplementedError("Factions are read-only.")

    def list_all(self) -> list[Faction]:
        """Retrieve all factions."""
        return self.repository.list_all()

    def get(self, faction_uuid: UUID) -> Faction | None:
        """Retrieve a faction by its UUID."""
        return self.repository.get_by_uuid(faction_uuid)

    def get_by_name(self, name: str) -> Faction | None:
        """Retrieve a faction by its name (case-insensitive)."""
        return self.repository.get_by_name(name)

    def update(
        self,
        faction_uuid: UUID,
        data: FactionDTO,
    ) -> Faction | None:
        raise NotImplementedError("Factions are read-only.")

    def delete(self, faction_uuid: UUID) -> bool:
        raise NotImplementedError("Factions are read-only.")
