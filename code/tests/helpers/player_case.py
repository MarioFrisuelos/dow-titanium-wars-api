"""Shared test data for the player tests."""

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
    Player,
)
from src.models.enums import (
    EnvironmentType,
    FactionAlignment,
    MatchResult,
)
from src.schemas.player_dto import PlayerDTO

MISSING_ID = 999
CREATED_AT = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)

GABRIEL = 1
WARBOSS = 2
VETERAN = 3


class PlayerTestCase(unittest.TestCase):
    """Create an isolated SQLite database with known test data.

    Data created for every test:
    - Factions 1 (Space Marines), 2 (Orks) and 3 (Eldar), with zero
      leaderboard rows (from the fixture).
    - Player 1: Gabriel, gabriel@example.com, prefers Space Marines, active.
    - Player 2: Warboss, no email, prefers Orks, active.
    - Player 3: Veteran, no email, no faction, retired.
      All three created and updated at 2026-01-01 12:00 UTC.
    - Missions 1 and 2 in one campaign.
    - Participant 1: Space Marines in mission 1, played by Gabriel, with a
      victory match record that also has player 1.
    - Participant 2: Orks in mission 1, no player.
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
                    Faction(name="Space Marines", alignment=FactionAlignment.IMPERIUM),
                    Faction(name="Orks", alignment=FactionAlignment.XENOS),
                    Faction(name="Eldar", alignment=FactionAlignment.XENOS),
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
                ]
            )
            session.flush()

            seed_leaderboard(session)

            for nickname, email, faction_id, is_active in [
                ("Gabriel", "gabriel@example.com", 1, True),
                ("Warboss", None, 2, True),
                ("Veteran", None, None, False),
            ]:
                session.add(
                    Player(
                        nickname=nickname,
                        email=email,
                        preferred_faction_id=faction_id,
                        is_active=is_active,
                        created_at=CREATED_AT,
                        updated_at=CREATED_AT,
                    )
                )
            session.flush()

            first = MissionParticipant(
                mission_id=1,
                faction_id=1,
                team_number=1,
                player_id=GABRIEL,
            )
            session.add(first)
            session.add(MissionParticipant(mission_id=1, faction_id=2, team_number=2))
            session.flush()

            session.add(
                MatchRecord(
                    participant_id=first.id,
                    result=MatchResult.VICTORY,
                    recorded_at=CREATED_AT,
                    player_id=GABRIEL,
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

    def saved(self, model, row_id: int):
        with self.db_client.session() as session:
            return session.get(model, row_id)

    @staticmethod
    def dto(
        nickname="Commissar",
        email=None,
        preferred_faction_id=None,
        is_active=True,
    ) -> PlayerDTO:
        return PlayerDTO(
            nickname=nickname,
            email=email,
            preferred_faction_id=preferred_faction_id,
            is_active=is_active,
        )
