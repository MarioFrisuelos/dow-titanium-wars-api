from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    Enum as SQLEnum,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base
from .enums import EnvironmentType, MissionStatus

if TYPE_CHECKING:
    from .campaign import Campaign
    from .mission_participant import MissionParticipant


class Mission(Base):
    __tablename__ = "mission"

    __table_args__ = (
        CheckConstraint(
            "sequence_number >= 1",
            name="ck_mission_sequence_positive",
        ),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
    )

    campaign_id: Mapped[int] = mapped_column(
        ForeignKey("campaign.id", ondelete="CASCADE"),
        nullable=False,
    )

    name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    description_objective: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    sequence_number: Mapped[int] = mapped_column(
        nullable=False,
    )

    environment_type: Mapped[EnvironmentType] = mapped_column(
        SQLEnum(
            EnvironmentType,
            values_callable=lambda enum: [member.value for member in enum],
            native_enum=False,
            create_constraint=True,
            validate_strings=True,
            name="environment_type_enum",
        ),
        nullable=False,
    )

    status: Mapped[MissionStatus] = mapped_column(
        SQLEnum(
            MissionStatus,
            values_callable=lambda enum: [member.value for member in enum],
            native_enum=False,
            create_constraint=True,
            validate_strings=True,
            name="mission_status_enum",
        ),
        default=MissionStatus.PENDING,
        nullable=False,
    )

    outcome_description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    campaign: Mapped[Campaign] = relationship(
        back_populates="missions",
    )

    participants: Mapped[list[MissionParticipant]] = relationship(
        back_populates="mission",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
