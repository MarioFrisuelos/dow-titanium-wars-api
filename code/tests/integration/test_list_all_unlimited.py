"""Integration tests: "list all" returns every row, not only the first 100.

BaseRepository.list_all() caps results at 100 rows. The mission, mission
participant and match record repositories override it, like the campaign and
faction repositories, so their services and the missions endpoint return
every row.

Run from code/ with:
    python -m unittest tests.integration.test_list_all_unlimited -v
"""

import os
import tempfile
import unittest

from src.api.controllers import mission_controller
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
from src.services.match_record_service import MatchRecordService
from src.services.mission_participant_service import MissionParticipantService
from src.services.mission_service import MissionService

ROW_COUNT = 150


class ListAllUnlimitedTest(unittest.TestCase):
    """Create more than 100 missions, participants and match records.

    Data created for every test:
    - One campaign and one faction.
    - 150 missions, each with one participant and one match record.
    """

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        database_url = f"sqlite:///{self.temp_dir.name}/test_campaign.db"

        # The API builds its own client from DATABASE_URL.
        self.previous_url = os.environ.get("DATABASE_URL")
        os.environ["DATABASE_URL"] = database_url

        self.db_client = SqliteClient(database_url)
        Base.metadata.create_all(self.db_client.engine)

        with self.db_client.session() as session:
            campaign = Campaign(name="Long Crusade")
            faction = Faction(name="Space Marines", alignment=FactionAlignment.IMPERIUM)
            session.add_all([campaign, faction])

            for number in range(1, ROW_COUNT + 1):
                mission = Mission(
                    campaign=campaign,
                    name=f"Mission {number}",
                    description_objective="Hold the objective",
                    sequence_number=number,
                    environment_type=EnvironmentType.NORMAL,
                )
                participant = MissionParticipant(mission=mission, faction=faction)
                session.add_all(
                    [
                        mission,
                        participant,
                        MatchRecord(participant=participant, result=MatchResult.VICTORY),
                    ]
                )

    def tearDown(self) -> None:
        self.db_client.close()

        if self.previous_url is None:
            os.environ.pop("DATABASE_URL", None)
        else:
            os.environ["DATABASE_URL"] = self.previous_url

        self.temp_dir.cleanup()

    def assertAllRowsInOrder(self, rows):
        ids = [row.id for row in rows]

        self.assertEqual(len(ids), ROW_COUNT)
        self.assertEqual(ids, sorted(ids))

    def test_mission_service_list_all(self):
        with self.db_client.session() as session:
            self.assertAllRowsInOrder(MissionService(session).list_all())

    def test_mission_participant_service_list_all(self):
        with self.db_client.session() as session:
            self.assertAllRowsInOrder(MissionParticipantService(session).list_all())

    def test_match_record_service_list_all(self):
        with self.db_client.session() as session:
            self.assertAllRowsInOrder(MatchRecordService(session).list_all())

    def test_list_missions_endpoint(self):
        missions = mission_controller.list_missions()

        self.assertEqual(len(missions), ROW_COUNT)
        self.assertEqual(missions[-1]["name"], f"Mission {ROW_COUNT}")


if __name__ == "__main__":
    unittest.main()
