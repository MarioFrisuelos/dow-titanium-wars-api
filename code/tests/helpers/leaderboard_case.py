"""Shared test data for the leaderboard tests."""

import os
import tempfile
import unittest

from sqlalchemy import func, select

from src.db.seed.leaderboard_seed import seed_leaderboard
from src.db.sqlite_client import SqliteClient
from src.models import (
    Base,
    Campaign,
    Faction,
    Leaderboard,
    Mission,
    MissionParticipant,
)
from src.models.enums import (
    EnvironmentType,
    FactionAlignment,
    MatchResult,
)
from src.schemas.match_record_dto import MatchRecordDTO
from src.services.match_record_service import MatchRecordService

SPACE_MARINES = 1
ORKS = 2
ELDAR = 3


class LeaderboardTestCase(unittest.TestCase):
    """Create an isolated SQLite database with known test data.

    Data created for every test:
    - One campaign.
    - Factions 1 (Space Marines), 2 (Orks) and 3 (Eldar).
    - Zero leaderboard rows for the three factions, from the fixture.
    - No missions, participants or match records: use record().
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
            session.add_all(
                [
                    Campaign(name="Imperial Crusade"),
                    Faction(name="Space Marines", alignment=FactionAlignment.IMPERIUM),
                    Faction(name="Orks", alignment=FactionAlignment.XENOS),
                    Faction(name="Eldar", alignment=FactionAlignment.XENOS),
                ]
            )
            session.flush()

            seed_leaderboard(session)

        self.mission_count = 0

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

    def entry(self, faction_name: str) -> Leaderboard:
        with self.db_client.session() as session:
            return session.scalar(
                select(Leaderboard)
                .join(Faction)
                .where(Faction.name == faction_name)
            )

    def add_participant(self, faction_id: int) -> int:
        """Add a faction to a new mission and return the participant ID.

        Each match needs its own participant, and a faction can take
        part in a mission only once, so every call adds a mission.
        """

        self.mission_count += 1

        with self.db_client.session() as session:
            mission = Mission(
                campaign_id=1,
                name=f"Battle {self.mission_count}",
                description_objective="Win the battle",
                sequence_number=self.mission_count,
                environment_type=EnvironmentType.NORMAL,
            )
            session.add(mission)
            session.flush()

            participant = MissionParticipant(
                mission_id=mission.id,
                faction_id=faction_id,
            )
            session.add(participant)
            session.flush()

            return participant.id

    def record(self, faction_id: int, result: MatchResult) -> int:
        """Create a match record through the service and return its ID."""

        participant_id = self.add_participant(faction_id)

        with self.db_client.session() as session:
            match_record = MatchRecordService(session).create(
                MatchRecordDTO(participant_id=participant_id, result=result)
            )
            return match_record.id
