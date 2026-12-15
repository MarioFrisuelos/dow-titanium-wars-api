from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base

if TYPE_CHECKING:
    from .mission import Mission
    from .faction import Faction
    from .match_record import MatchRecord
    from .player import Player


class MissionParticipant(Base):
    __tablename__ = "mission_participant"

    __table_args__ = (
        UniqueConstraint(
            "mission_id",
            "faction_id",
            name="uq_mission_participant_faction",
        ),
        CheckConstraint(
            "team_number IS NULL OR team_number >= 1",
            name="ck_participant_team_positive",
        ),
        # A player takes part in a mission only once. An index, not a
        # table constraint, so existing SQLite databases can add it.
        # NULL player IDs never conflict.
        Index(
            "uq_mission_participant_player",
            "mission_id",
            "player_id",
            unique=True,
        ),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
    )

    mission_id: Mapped[int] = mapped_column(
        ForeignKey("mission.id", ondelete="CASCADE"),
        nullable=False,
    )

    faction_id: Mapped[int] = mapped_column(
        ForeignKey("faction.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    # Optional: who played this faction in the mission.
    player_id: Mapped[int | None] = mapped_column(
        ForeignKey("player.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )

    team_number: Mapped[int | None] = mapped_column(
        nullable=True,
    )

    mission: Mapped[Mission] = relationship(
        back_populates="participants",
    )

    faction: Mapped[Faction] = relationship(
        back_populates="participants",
    )

    player: Mapped[Player | None] = relationship()

    match_record: Mapped[MatchRecord | None] = relationship(
        back_populates="participant",
        uselist=False,
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
