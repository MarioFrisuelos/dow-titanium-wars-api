from sqlalchemy import select
from sqlalchemy.orm import Session

from src.db.factory import create_database_client
from src.db.seed.campaign_seed import campaign_seed_uuid
from src.models.campaign import Campaign
from src.models.faction import Faction
from src.models.mission import Mission
from src.models.mission_participant import MissionParticipant

# Each mission is identified by its seed campaign key and its name.
# team_number None means the faction fights without a team.
PARTICIPANTS = [
    # Fall of Kronus
    {
        "campaign_key": "fall-of-kronus",
        "mission_name": "The First Assault",
        "faction_name": "Space Marines",
        "team_number": 1,
    },
    {
        "campaign_key": "fall-of-kronus",
        "mission_name": "The First Assault",
        "faction_name": "Orks",
        "team_number": 2,
    },
    {
        "campaign_key": "fall-of-kronus",
        "mission_name": "Advance to the Citadel",
        "faction_name": "Space Marines",
        "team_number": 1,
    },
    {
        "campaign_key": "fall-of-kronus",
        "mission_name": "Advance to the Citadel",
        "faction_name": "Imperial Guard",
        "team_number": 1,
    },
    {
        "campaign_key": "fall-of-kronus",
        "mission_name": "Advance to the Citadel",
        "faction_name": "Tau Empire",
        "team_number": 2,
    },
    {
        "campaign_key": "fall-of-kronus",
        "mission_name": "Defend the Outpost",
        "faction_name": "Space Marines",
        "team_number": 1,
    },
    {
        "campaign_key": "fall-of-kronus",
        "mission_name": "Defend the Outpost",
        "faction_name": "Necrons",
        "team_number": 2,
    },
    {
        "campaign_key": "fall-of-kronus",
        "mission_name": "The Final Stand",
        "faction_name": "Space Marines",
        "team_number": None,
    },
    {
        "campaign_key": "fall-of-kronus",
        "mission_name": "The Final Stand",
        "faction_name": "Eldar",
        "team_number": None,
    },
    {
        "campaign_key": "fall-of-kronus",
        "mission_name": "The Final Stand",
        "faction_name": "Orks",
        "team_number": None,
    },
    # Retribution Crusade
    {
        "campaign_key": "retribution-crusade",
        "mission_name": "The Emperor's Hammer",
        "faction_name": "Sisters of Battle",
        "team_number": 1,
    },
    {
        "campaign_key": "retribution-crusade",
        "mission_name": "The Emperor's Hammer",
        "faction_name": "Chaos Space Marines",
        "team_number": 2,
    },
    {
        "campaign_key": "retribution-crusade",
        "mission_name": "Purge the Heretics",
        "faction_name": "Sisters of Battle",
        "team_number": 1,
    },
    {
        "campaign_key": "retribution-crusade",
        "mission_name": "Purge the Heretics",
        "faction_name": "Adeptus Mechanicus",
        "team_number": 1,
    },
    {
        "campaign_key": "retribution-crusade",
        "mission_name": "Purge the Heretics",
        "faction_name": "Chaos Space Marines",
        "team_number": 2,
    },
]


def seed_mission_participants(session: Session) -> int:
    """Insert missing example mission participants.

    Factions, campaigns and missions must already exist.
    The caller manages the transaction.
    """

    inserted = 0

    # Resolve the actual database IDs of seeded missions.
    mission_ids = {}

    for data in PARTICIPANTS:
        key = (data["campaign_key"], data["mission_name"])

        if key in mission_ids:
            continue

        mission = session.scalar(
            select(Mission)
            .join(Campaign)
            .where(
                Campaign.uuid == campaign_seed_uuid(data["campaign_key"]),
                Mission.name == data["mission_name"],
            )
        )

        if mission is None:
            raise ValueError(
                f"Seed mission '{data['mission_name']}' not found. "
                "Run seed_missions.sh first."
            )

        mission_ids[key] = mission.id

    # Resolve faction IDs by name.
    faction_ids = dict(session.execute(select(Faction.name, Faction.id)).all())

    # Fetch (mission, faction) pairs already present.
    existing_participants = set(
        session.execute(
            select(MissionParticipant.mission_id, MissionParticipant.faction_id)
        ).all()
    )

    for data in PARTICIPANTS:
        faction_id = faction_ids.get(data["faction_name"])

        if faction_id is None:
            raise ValueError(
                f"Seed faction '{data['faction_name']}' not found. "
                "Run seed_factions.sh first."
            )

        mission_id = mission_ids[(data["campaign_key"], data["mission_name"])]
        identity = (mission_id, faction_id)

        if identity in existing_participants:
            continue

        participant = MissionParticipant(
            mission_id=mission_id,
            faction_id=faction_id,
            team_number=data["team_number"],
        )

        session.add(participant)
        existing_participants.add(identity)
        inserted += 1

    session.flush()

    return inserted


def main() -> None:
    """Execute the mission participant seed against the configured database."""

    db = create_database_client()

    try:
        with db.session() as session:
            inserted = seed_mission_participants(session)

        print(f"Mission participant seed completed. Inserted: {inserted}")

    finally:
        db.close()


if __name__ == "__main__":
    main()
