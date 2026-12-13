from typing import Generic, TypeVar

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.models.base import Base

ModelT = TypeVar("ModelT", bound=Base)
"""
This allos the repo to work with diff SQLAlchemy models

BaseRepository[Campaign]
BaseRepository[Faction]
BaseRepository[Mission]
"""


class BaseRepository(Generic[ModelT]):
    """Generic persistence operations for SQLAlchemy models."""

    def __init__(
        self,
        session: Session,
        model: type[ModelT],
    ) -> None:
        self.session = session
        self.model = model

    def add(self, entity: ModelT) -> ModelT:
        """Add an entity to the current transaction."""
        self.session.add(entity)
        self.session.flush()

        return entity

    def get_by_id(self, entity_id: int) -> ModelT | None:
        """Retrieve an entity using its primary key."""
        return self.session.get(self.model, entity_id)

    def list_all(
        self,
        limit: int = 100,
        offset: int = 0,
    ) -> list[ModelT]:
        """Retrieve entities ordered by primary key."""
        if not 1 <= limit <= 100:
            raise ValueError("limit must be between 1 and 100")

        if offset < 0:
            raise ValueError("offset cannot be negative")

        statement = (
            select(self.model).order_by(self.model.id).limit(limit).offset(offset)
        )

        return list(self.session.scalars(statement).all())

    def update(self, entity: ModelT) -> ModelT:
        """Flush pending changes and return the updated entity."""
        """Flush pending changes and return the updated entity."""
        self.session.flush()
        return entity

    def delete(self, entity: ModelT) -> None:
        """Delete an existing entity and flush the deletion."""
        """Delete an existing entity and flush the deletion."""
        self.session.delete(entity)
        self.session.flush()

    def flush(self) -> None:
        """Send pending changes to the database."""
        self.session.flush()
