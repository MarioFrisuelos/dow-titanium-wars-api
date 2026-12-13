from __future__ import annotations

from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from sqlalchemy import (
    Enum as SQLEnum,
    String,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base
from .enums import FactionAlignment

if TYPE_CHECKING:
    from .mission_participant import MissionParticipant


class Faction(Base):
    __tablename__ = "faction"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
    )

    uuid: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        default=uuid4,
        unique=True,
        nullable=False,
    )

    """
    That uniqueness constraint is important 
    because it provides database-level protection against duplicate names.
    """
    name: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False,
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    alignment: Mapped[FactionAlignment] = mapped_column(
        SQLEnum(
            FactionAlignment,
            values_callable=lambda enum: [member.value for member in enum],
            native_enum=False,
            create_constraint=True,
            validate_strings=True,
            name="faction_alignment_enum",
        ),
        nullable=False,
    )

    participants: Mapped[list[MissionParticipant]] = relationship(
        back_populates="faction",
        passive_deletes=True,
    )
