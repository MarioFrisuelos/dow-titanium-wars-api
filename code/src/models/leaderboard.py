from __future__ import annotations

from datetime import datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base

if TYPE_CHECKING:
    from .faction import Faction


class Leaderboard(Base):
    """One stored leaderboard row per faction.

    Rows are created by the leaderboard fixtures and only changed by
    the leaderboard service when a match record is created.
    """

    __tablename__ = "leaderboard"

    __table_args__ = (
        CheckConstraint(
            "total_wins >= 0 AND total_losses >= 0",
            name="ck_leaderboard_totals_positive",
        ),
        CheckConstraint(
            "win_rate >= 0 AND win_rate <= 100 "
            "AND loss_rate >= 0 AND loss_rate <= 100",
            name="ck_leaderboard_rates_percentage",
        ),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
    )

    # Unique: one leaderboard row per faction.
    faction_id: Mapped[int] = mapped_column(
        ForeignKey("faction.id", ondelete="RESTRICT"),
        unique=True,
        nullable=False,
    )

    total_wins: Mapped[int] = mapped_column(
        default=0,
        nullable=False,
    )

    total_losses: Mapped[int] = mapped_column(
        default=0,
        nullable=False,
    )

    win_rate: Mapped[float] = mapped_column(
        default=0.0,
        nullable=False,
    )

    loss_rate: Mapped[float] = mapped_column(
        default=0.0,
        nullable=False,
    )

    last_updated: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    faction: Mapped[Faction] = relationship()
