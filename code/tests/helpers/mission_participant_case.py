"""Shared test data for the mission participant tests.

Moved from tests/test_mission_participant.py.
"""

import os
import tempfile
import unittest

from sqlalchemy import func, select

from src.db.sqlite_client import SqliteClient
from src.models import (
    Base,
    Campaign,
    Faction,
    MatchRecord,
    Mission,
    MissionParticipant,
)
from src.models.enums import (
    EnvironmentType,
    FactionAlignment,
    MatchResult,
)
from src.schemas.mission_participant_dto import MissionParticipantDTO

MISSING_ID = 999


class ParticipantTestCase(unittest.TestCase):
    """Create an isolated SQLite database with known test data.

    Data created for every test:
    - Missions 1 and 2 in one campaign.
    - Factions 1 (Space Marines), 2 (Orks) and 3 (Eldar).
    - Participant 1: Space Marines in mission 1, team 1, with a match record.
    - Participant 2: Orks in mission 1, team 2.
    """

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        database_url = f"sqlite:///{self.temp_dir.name}/test_campaign.db"

        # The API and CLI build their own client from DATABASE_URL.
        self.previous_url = os.environ.get("DATABASE_URL")
        os.environ["DATABASE_URL"] = database_url

        self.db_client = SqliteClient(database_url)
        Base.metadata.create_all(self.db_client.engine)

        with self.db_client.session() as session:
            campaign = Campaign(name="Imperial Crusade")
            session.add_all(
                [
                    Mission(
                        campaign=campaign,
                        name="Planetfall",
                        description_objective="Capture the landing zone",
                        sequence_number=1,
                        environment_type=EnvironmentType.NORMAL,
                    ),
                    Mission(
                        campaign=campaign,
                        name="Hold the Line",
                        description_objective="Defend the base",
                        sequence_number=2,
                        environment_type=EnvironmentType.URBAN,
                    ),
                    Faction(name="Space Marines", alignment=FactionAlignment.IMPERIUM),
                    Faction(name="Orks", alignment=FactionAlignment.XENOS),
                    Faction(name="Eldar", alignment=FactionAlignment.XENOS),
                ]
            )
            session.flush()

            first = MissionParticipant(mission_id=1, faction_id=1, team_number=1)
            session.add(first)
            session.flush()
            session.add(MatchRecord(participant=first, result=MatchResult.VICTORY))
            session.add(MissionParticipant(mission_id=1, faction_id=2, team_number=2))

    def tearDown(self) -> None:
        self.db_client.close()

        if self.previous_url is None:
            os.environ.pop("DATABASE_URL", None)
        else:
            os.environ["DATABASE_URL"] = self.previous_url

        self.temp_dir.cleanup()

    def count(self, model) -> int:
        with self.db_client.session() as session:
            return session.scalar(select(func.count()).select_from(model))

    @staticmethod
    def dto(mission_id=1, faction_id=3, team_number=1) -> MissionParticipantDTO:
        return MissionParticipantDTO(
            mission_id=mission_id,
            faction_id=faction_id,
            team_number=team_number,
        )
