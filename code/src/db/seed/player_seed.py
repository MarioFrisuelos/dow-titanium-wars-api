from datetime import datetime, timezone
from uuid import UUID, uuid5

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.db.factory import create_database_client
from src.models.faction import Faction
from src.models.player import Player

# Fixed namespace for generating reproducible seed UUIDs.
SEED_NAMESPACE = UUID("3f1c9a52-7d4e-4b8a-9c61-2e5f0d7b8a14")


def player_seed_uuid(key: str) -> UUID:
    """Generate a stable UUID for a seeded player."""
    return uuid5(SEED_NAMESPACE, f"dow-player:{key}")


# Example players. They are not linked to the seeded mission
# participants, which keep player_id empty.
PLAYERS = [
    {
        "key": "gabriel",
        "nickname": "Gabriel",
        "email": "gabriel@example.com",
        "faction_name": "Space Marines",
        "is_active": True,
    },
    {
        "key": "warboss",
        "nickname": "Warboss",
        "email": None,
        "faction_name": "Orks",
        "is_active": True,
    },
    {
        "key": "farseer",
        "nickname": "Farseer",
        "email": "farseer@example.com",
        "faction_name": None,
        "is_active": True,
    },
    {
        "key": "veteran",
        "nickname": "Veteran",
        "email": None,
        "faction_name": "Imperial Guard",
        "is_active": False,
    },
]


def seed_players(session: Session) -> int:
    """Insert missing example players.

    Factions must already exist for the players that prefer one.
    Returns the number of new players inserted.
    The caller manages the transaction.
    """

    faction_ids = dict(session.execute(select(Faction.name, Faction.id)).all())
    existing_uuids = set(session.scalars(select(Player.uuid)).all())

    loaded_at = datetime.now(timezone.utc)
    inserted = 0

    for data in PLAYERS:
        player_uuid = player_seed_uuid(data["key"])

        if player_uuid in existing_uuids:
            continue

        faction_id = None

        if data["faction_name"] is not None:
            faction_id = faction_ids.get(data["faction_name"])

            if faction_id is None:
                raise ValueError(
                    f"Seed faction '{data['faction_name']}' not found. "
                    "Run seed_factions.sh first."
                )

        session.add(
            Player(
                uuid=player_uuid,
                nickname=data["nickname"],
                email=data["email"],
                preferred_faction_id=faction_id,
                is_active=data["is_active"],
                created_at=loaded_at,
                updated_at=loaded_at,
            )
        )
        inserted += 1

    session.flush()

    return inserted


def main() -> None:
    """Execute the player seed against the configured database."""

    db = create_database_client()

    try:
        with db.session() as session:
            inserted = seed_players(session)

        print(f"Player seed completed. Inserted: {inserted}")

    finally:
        db.close()


if __name__ == "__main__":
    main()
