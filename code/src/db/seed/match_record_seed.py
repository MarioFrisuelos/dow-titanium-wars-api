from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.db.factory import create_database_client
from src.db.seed.campaign_seed import campaign_seed_uuid
from src.models.campaign import Campaign
from src.models.faction import Faction
from src.models.match_record import MatchRecord
from src.models.mission import Mission
from src.models.mission_participant import MissionParticipant
from src.models.enums import MatchResult
from src.schemas.match_record_dto import MatchRecordDTO
from src.services.match_record_service import MatchRecordService

# Each participant is identified by its seed campaign key, mission name
# and faction name. "Defend the Outpost" and "Purge the Heretics" are
# left without results so match records can be created by hand.
MATCH_RECORDS = [
    # Fall of Kronus
    {
        "campaign_key": "fall-of-kronus",
        "mission_name": "The First Assault",
        "faction_name": "Space Marines",
        "result": MatchResult.VICTORY,
        "recorded_at": datetime(2026, 11, 2, 19, 30, tzinfo=timezone.utc),
    },
    {
        "campaign_key": "fall-of-kronus",
        "mission_name": "The First Assault",
        "faction_name": "Orks",
        "result": MatchResult.DEFEAT,
        "recorded_at": datetime(2026, 11, 2, 19, 30, tzinfo=timezone.utc),
    },
    {
        "campaign_key": "fall-of-kronus",
        "mission_name": "Advance to the Citadel",
        "faction_name": "Space Marines",
        "result": MatchResult.DEFEAT,
        "recorded_at": datetime(2026, 11, 9, 20, 15, tzinfo=timezone.utc),
    },
    {
        "campaign_key": "fall-of-kronus",
        "mission_name": "Advance to the Citadel",
        "faction_name": "Imperial Guard",
        "result": MatchResult.DEFEAT,
        "recorded_at": datetime(2026, 11, 9, 20, 15, tzinfo=timezone.utc),
    },
    {
        "campaign_key": "fall-of-kronus",
        "mission_name": "Advance to the Citadel",
        "faction_name": "Tau Empire",
        "result": MatchResult.VICTORY,
        "recorded_at": datetime(2026, 11, 9, 20, 15, tzinfo=timezone.utc),
    },
    {
        "campaign_key": "fall-of-kronus",
        "mission_name": "The Final Stand",
        "faction_name": "Space Marines",
        "result": MatchResult.DRAW,
        "recorded_at": datetime(2026, 11, 23, 21, 0, tzinfo=timezone.utc),
    },
    {
        "campaign_key": "fall-of-kronus",
        "mission_name": "The Final Stand",
        "faction_name": "Eldar",
        "result": MatchResult.DRAW,
        "recorded_at": datetime(2026, 11, 23, 21, 0, tzinfo=timezone.utc),
    },
    {
        "campaign_key": "fall-of-kronus",
        "mission_name": "The Final Stand",
        "faction_name": "Orks",
        "result": MatchResult.DEFEAT,
        "recorded_at": datetime(2026, 11, 23, 21, 0, tzinfo=timezone.utc),
    },
    # Retribution Crusade
    {
        "campaign_key": "retribution-crusade",
        "mission_name": "The Emperor's Hammer",
        "faction_name": "Sisters of Battle",
        "result": MatchResult.VICTORY,
        "recorded_at": datetime(2026, 12, 5, 18, 45, tzinfo=timezone.utc),
    },
    {
        "campaign_key": "retribution-crusade",
        "mission_name": "The Emperor's Hammer",
        "faction_name": "Chaos Space Marines",
        "result": MatchResult.DEFEAT,
        "recorded_at": datetime(2026, 12, 5, 18, 45, tzinfo=timezone.utc),
    },
]


def seed_match_records(session: Session) -> int:
    """Insert missing example match records.

    Factions, campaigns, missions and mission participants must already
    exist, and so must the leaderboard rows (seed_leaderboard.sh).
    The caller manages the transaction.
    """

    match_record_service = MatchRecordService(session)

    inserted = 0

    # Fetch participants that already have a match record.
    recorded_participants = set(session.scalars(select(MatchRecord.participant_id)))

    for data in MATCH_RECORDS:
        participant = session.scalar(
            select(MissionParticipant)
            .join(Mission)
            .join(Campaign)
            .join(Faction)
            .where(
                Campaign.uuid == campaign_seed_uuid(data["campaign_key"]),
                Mission.name == data["mission_name"],
                Faction.name == data["faction_name"],
            )
        )

        if participant is None:
            raise ValueError(
                f"Seed participant '{data['faction_name']}' in "
                f"'{data['mission_name']}' not found. "
                "Run seed_participants.sh first."
            )

        if participant.id in recorded_participants:
            continue

        # Created through the service so the leaderboard is updated too.
        match_record_service.create(
            MatchRecordDTO(
                participant_id=participant.id,
                result=data["result"],
                recorded_at=data["recorded_at"],
            )
        )

        recorded_participants.add(participant.id)
        inserted += 1

    session.flush()

    return inserted


def main() -> None:
    """Execute the match record seed against the configured database."""

    db = create_database_client()

    try:
        with db.session() as session:
            inserted = seed_match_records(session)

        print(f"Match record seed completed. Inserted: {inserted}")

    finally:
        db.close()


if __name__ == "__main__":
    main()
