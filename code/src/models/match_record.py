from __future__ import annotations

from datetime import datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import (
    DateTime,
    Enum as SQLEnum,
    ForeignKey,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base
from .enums import MatchResult

if TYPE_CHECKING:
    from .mission_participant import MissionParticipant
    from .player import Player


class MatchRecord(Base):
    __tablename__ = "match_record"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
    )

    participant_id: Mapped[int] = mapped_column(
        ForeignKey(
            "mission_participant.id",
            ondelete="CASCADE",
        ),
        unique=True,
        nullable=False,
    )

    # Optional: always the same player as the participant's.
    player_id: Mapped[int | None] = mapped_column(
        ForeignKey("player.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )

    result: Mapped[MatchResult] = mapped_column(
        SQLEnum(
            MatchResult,
            values_callable=lambda enum: [member.value for member in enum],
            native_enum=False,
            create_constraint=True,
            validate_strings=True,
            name="match_result_enum",
        ),
        nullable=False,
    )

    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    participant: Mapped[MissionParticipant] = relationship(
        back_populates="match_record",
    )

    player: Mapped[Player | None] = relationship()
