from __future__ import annotations

from datetime import datetime, timezone
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    String,
    Uuid,
    func,
    true,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base

if TYPE_CHECKING:
    from .faction import Faction


class Player(Base):
    """A person who plays missions, identified by a unique nickname.

    Players are never deleted by the app: they are retired by setting
    is_active to False, so their history is kept.
    """

    __tablename__ = "player"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
    )

    preferred_faction_id: Mapped[int | None] = mapped_column(
        ForeignKey("faction.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    uuid: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        default=uuid4,
        unique=True,
        nullable=False,
    )

    nickname: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    # Stored lowercased; many players may have no email.
    email: Mapped[str | None] = mapped_column(
        String(255),
        unique=True,
        nullable=True,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default=true(),
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    preferred_faction: Mapped[Faction | None] = relationship()


# Nicknames are unique ignoring case (ASCII letters in SQLite; the service
# also checks with casefold()).
Index(
    "uq_player_nickname_lower",
    func.lower(Player.nickname),
    unique=True,
)
