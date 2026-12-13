from uuid import UUID, uuid5

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.db.factory import create_database_client
from src.models.campaign import Campaign

# Fixed namespace for generating reproducible seed UUIDs.
SEED_NAMESPACE = UUID("e6fa3acc-2c66-4fc5-a44d-a7652d17ec4c")


def campaign_seed_uuid(key: str) -> UUID:
    """Generate a stable UUID for a seeded campaign."""
    return uuid5(SEED_NAMESPACE, f"dow-campaign:{key}")


CAMPAIGNS = [
    {
        "key": "fall-of-kronus",
        "name": "The Fall of Kronus",
        "description": (
            "The Imperium launches a crusade to reclaim " "a sector consumed by war."
        ),
    },
    {
        "key": "retribution-crusade",
        "name": "Retribution Crusade",
        "description": (
            "A desperate Imperial campaign against "
            "the forces of Chaos and the Xenos threat."
        ),
    },
]


def seed_campaigns(session: Session) -> int:
    """Insert missing sample campaigns.

    Returns the number of newly inserted campaigns.
    The caller manages the transaction.
    """

    inserted = 0

    for data in CAMPAIGNS:
        campaign_uuid = campaign_seed_uuid(data["key"])

        existing = session.scalar(
            select(Campaign).where(Campaign.uuid == campaign_uuid)
        )

        if existing is not None:
            continue

        campaign = Campaign(
            uuid=campaign_uuid,
            name=data["name"],
            description=data["description"],
            start_at=None,
            ends_at=None,
        )

        session.add(campaign)
        inserted += 1

    session.flush()

    return inserted


def main() -> None:
    """Execute the campaign seed against the configured database."""

    db = create_database_client()

    try:
        with db.session() as session:
            inserted = seed_campaigns(session)

        print(f"Campaign seed completed. Inserted: {inserted}")

    finally:
        db.close()


if __name__ == "__main__":
    main()
