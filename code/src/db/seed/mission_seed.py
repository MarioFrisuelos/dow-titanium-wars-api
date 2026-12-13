from sqlalchemy import select
from sqlalchemy.orm import Session

from src.db.factory import create_database_client
from src.db.seed.campaign_seed import campaign_seed_uuid
from src.models.campaign import Campaign
from src.models.enums import EnvironmentType, MissionStatus
from src.models.mission import Mission

MISSIONS = [
    {
        "campaign_key": "fall-of-kronus",
        "name": "The First Assault",
        "description_objective": (
            "Capture the enemy forward base and secure "
            "a foothold. On victory, advance to the Citadel. "
            "On defeat, defend the Outpost."
        ),
        "sequence_number": 1,
        "environment_type": EnvironmentType.URBAN,
    },
    {
        "campaign_key": "fall-of-kronus",
        "name": "Advance to the Citadel",
        "description_objective": (
            "Victory branch: assault the fortified Citadel "
            "and eliminate its defenders."
        ),
        "sequence_number": 2,
        "environment_type": EnvironmentType.URBAN,
    },
    {
        "campaign_key": "fall-of-kronus",
        "name": "Defend the Outpost",
        "description_objective": (
            "Defeat branch: rally the surviving troops " "and hold the defensive line."
        ),
        "sequence_number": 2,
        "environment_type": EnvironmentType.NORMAL,
    },
    {
        "campaign_key": "fall-of-kronus",
        "name": "The Final Stand",
        "description_objective": (
            "Confront the enemy commander and determine " "the fate of Kronus."
        ),
        "sequence_number": 3,
        "environment_type": EnvironmentType.URBAN,
    },
    {
        "campaign_key": "retribution-crusade",
        "name": "The Emperor's Hammer",
        "description_objective": (
            "Destroy the Chaos supply lines and establish "
            "Imperial control over the region."
        ),
        "sequence_number": 1,
        "environment_type": EnvironmentType.NORMAL,
    },
    {
        "campaign_key": "retribution-crusade",
        "name": "Purge the Heretics",
        "description_objective": (
            "Assault the Chaos stronghold and purge " "its defenders."
        ),
        "sequence_number": 2,
        "environment_type": EnvironmentType.URBAN,
    },
]


def seed_missions(session: Session) -> int:
    """Insert missing example missions.

    Campaigns must already exist.
    The caller manages the transaction.
    """

    inserted = 0

    # Resolve the actual database IDs of seeded campaigns.
    campaign_ids = {}

    for data in MISSIONS:
        key = data["campaign_key"]

        if key in campaign_ids:
            continue

        campaign = session.scalar(
            select(Campaign).where(Campaign.uuid == campaign_seed_uuid(key))
        )

        if campaign is None:
            raise ValueError(
                f"Seed campaign '{key}' not found. " "Run seed_campaigns.sh first."
            )

        campaign_ids[key] = campaign.id

    # Fetch names already present in each campaign.
    existing_missions = set(
        session.execute(select(Mission.campaign_id, Mission.name)).all()
    )

    for data in MISSIONS:
        campaign_id = campaign_ids[data["campaign_key"]]
        identity = (campaign_id, data["name"])

        if identity in existing_missions:
            continue

        mission = Mission(
            campaign_id=campaign_id,
            name=data["name"],
            description_objective=data["description_objective"],
            sequence_number=data["sequence_number"],
            environment_type=data["environment_type"],
            status=MissionStatus.PENDING,
            outcome_description=None,
        )

        session.add(mission)
        existing_missions.add(identity)
        inserted += 1

    session.flush()

    return inserted


def main() -> None:
    """Execute the mission seed against the configured database."""

    db = create_database_client()

    try:
        with db.session() as session:
            inserted = seed_missions(session)

        print(f"Mission seed completed. Inserted: {inserted}")

    finally:
        db.close()


if __name__ == "__main__":
    main()
