from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.models.faction import Faction
from src.models.leaderboard import Leaderboard


def seed_leaderboard(session: Session) -> int:
    """Insert a zero leaderboard row for every faction that has none.

    Existing rows are left unchanged, so it is safe to run again.
    Factions must already exist.
    Returns the number of new rows inserted.
    Does not commit the transaction.
    """

    faction_ids = session.scalars(select(Faction.id).order_by(Faction.id)).all()
    existing_ids = set(session.scalars(select(Leaderboard.faction_id)).all())

    loaded_at = datetime.now(timezone.utc)

    new_entries = [
        Leaderboard(
            faction_id=faction_id,
            total_wins=0,
            total_losses=0,
            win_rate=0.0,
            loss_rate=0.0,
            last_updated=loaded_at,
        )
        for faction_id in faction_ids
        if faction_id not in existing_ids
    ]

    if not new_entries:
        return 0

    session.add_all(new_entries)
    session.flush()

    return len(new_entries)
