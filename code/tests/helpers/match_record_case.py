"""Shared test data for the match record tests.

Moved from tests/test_match_record.py.
"""

import os
import tempfile
import unittest
from datetime import datetime, timezone

from sqlalchemy import func, select

from src.db.seed.leaderboard_seed import seed_leaderboard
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
from src.schemas.match_record_dto import MatchRecordDTO

MISSING_ID = 999
RECORDED_AT = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)


class MatchRecordTestCase(unittest.TestCase):
    """Create an isolated SQLite database with known test data.

    Data created for every test:
    - Missions 1 and 2 in one campaign.
    - Factions 1 (Space Marines), 2 (Orks) and 3 (Eldar).
    - Participant 1: Space Marines in mission 1.
    - Participant 2: Orks in mission 1.
    - Participant 3: Eldar in mission 2.
    - Match record 1: participant 1, victory, recorded 2026-01-01 12:00 UTC.
    - Zero leaderboard rows for the three factions (from the fixture).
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

            # Creating a match record updates the leaderboard rows.
            seed_leaderboard(session)

            session.add_all(
                [
                    MissionParticipant(mission_id=1, faction_id=1),
                    MissionParticipant(mission_id=1, faction_id=2),
                    MissionParticipant(mission_id=2, faction_id=3),
                ]
            )
            session.flush()

            session.add(
                MatchRecord(
                    participant_id=1,
                    result=MatchResult.VICTORY,
                    recorded_at=RECORDED_AT,
                )
            )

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

    def saved(self, match_record_id: int) -> MatchRecord:
        with self.db_client.session() as session:
            return session.get(MatchRecord, match_record_id)

    @staticmethod
    def dto(
        participant_id=2,
        result=MatchResult.DEFEAT,
        recorded_at=None,
    ) -> MatchRecordDTO:
        return MatchRecordDTO(
            participant_id=participant_id,
            result=result,
            recorded_at=recorded_at,
        )
