import pytest

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from src.models import (
    Campaign,
    Faction,
    Mission,
    MissionParticipant,
    MatchRecord,
)
from src.models.enums import (
    EnvironmentType,
    FactionAlignment,
    MatchResult,
)


def create_campaign_with_participant(session):
    """Create reusable valid campaign test data."""

    campaign = Campaign(
        name="Imperial Crusade",
        description="A planetary conquest",
    )

    faction = Faction(
        name="Space Marines",
        alignment=FactionAlignment.IMPERIUM,
    )

    mission = Mission(
        name="Planetfall",
        description_objective="Capture the landing zone",
        sequence_number=1,
        environment_type=EnvironmentType.NORMAL,
        campaign=campaign,
    )

    participant = MissionParticipant(
        mission=mission,
        faction=faction,
        team_number=1,
    )

    session.add(participant)
    session.flush()

    return campaign, faction, mission, participant


def test_campaign_relationships(db_client):
    """Verify the campaign-to-participant relationship chain."""

    # Arrange
    with db_client.session() as session:
        create_campaign_with_participant(session)

    # Act
    with db_client.session() as session:
        campaign = session.scalar(
            select(Campaign).where(Campaign.name == "Imperial Crusade")
        )

        # Assert
        assert campaign is not None
        assert len(campaign.missions) == 1

        mission = campaign.missions[0]

        assert mission.name == "Planetfall"
        assert mission.sequence_number == 1
        assert len(mission.participants) == 1

        participant = mission.participants[0]

        assert participant.team_number == 1
        assert participant.faction.name == "Space Marines"


def test_duplicate_mission_participant(db_client):
    """Reject a faction participating twice in the same mission."""

    # Arrange and Act
    with pytest.raises(IntegrityError):
        with db_client.session() as session:
            _, faction, mission, _ = create_campaign_with_participant(session)

            duplicate = MissionParticipant(
                mission=mission,
                faction=faction,
                team_number=2,
            )

            session.add(duplicate)

    # Assert: rollback removes the original participant too
    with db_client.session() as session:
        count = session.scalar(select(func.count()).select_from(MissionParticipant))

    assert count == 0


def test_invalid_team_number(db_client):
    """Reject non-positive team numbers."""

    # Arrange and Act
    with pytest.raises(IntegrityError):
        with db_client.session() as session:
            _, _, _, participant = create_campaign_with_participant(session)

            participant.team_number = -1

    # Assert
    with db_client.session() as session:
        count = session.scalar(select(func.count()).select_from(MissionParticipant))

    assert count == 0


def test_one_match_record_per_participant(db_client):
    """A participant can have only one recorded result."""

    # Arrange
    with db_client.session() as session:
        _, _, _, participant = create_campaign_with_participant(session)
        participant_id = participant.id

    # Act and Assert
    with pytest.raises(IntegrityError):
        with db_client.session() as session:
            session.add_all(
                [
                    MatchRecord(
                        participant_id=participant_id,
                        result=MatchResult.VICTORY,
                    ),
                    MatchRecord(
                        participant_id=participant_id,
                        result=MatchResult.DEFEAT,
                    ),
                ]
            )

    # Verify neither result was committed
    with db_client.session() as session:
        count = session.scalar(select(func.count()).select_from(MatchRecord))

    assert count == 0


def test_campaign_cascade_deletion(db_client):
    """Deleting a campaign deletes its dependent mission data."""

    # Arrange
    with db_client.session() as session:
        campaign, faction, _, participant = create_campaign_with_participant(session)

        session.add(
            MatchRecord(
                participant=participant,
                result=MatchResult.VICTORY,
            )
        )

        campaign_id = campaign.id
        faction_id = faction.id

    # Act
    with db_client.session() as session:
        campaign = session.get(Campaign, campaign_id)

        assert campaign is not None

        session.delete(campaign)

    # Assert
    with db_client.session() as session:
        assert session.get(Campaign, campaign_id) is None

        assert session.scalar(select(func.count()).select_from(Mission)) == 0

        assert session.scalar(select(func.count()).select_from(MissionParticipant)) == 0

        assert session.scalar(select(func.count()).select_from(MatchRecord)) == 0

        # Factions are shared and must remain
        assert session.get(Faction, faction_id) is not None
