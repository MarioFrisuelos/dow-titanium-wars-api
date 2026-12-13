"""Integration tests for MissionParticipantService.

The service runs against an isolated SQLite database.

Run from code/ with:
    python -m unittest tests.integration.test_mission_participant_service -v
"""

from src.models import (
    MatchRecord,
    MissionParticipant,
)
from src.services.mission_participant_service import MissionParticipantService
from src.services.mission_service import MissionService
from tests.helpers.mission_participant_case import MISSING_ID, ParticipantTestCase


class MissionParticipantServiceTest(ParticipantTestCase):
    # Create
    def test_create(self):
        with self.db_client.session() as session:
            participant = MissionParticipantService(session).create(self.dto())
            participant_id = participant.id

        with self.db_client.session() as session:
            saved = session.get(MissionParticipant, participant_id)

            self.assertEqual(
                (saved.mission_id, saved.faction_id, saved.team_number), (1, 3, 1)
            )

    def test_create_without_team(self):
        with self.db_client.session() as session:
            participant = MissionParticipantService(session).create(
                self.dto(team_number=None)
            )

            self.assertIsNone(participant.team_number)

    def test_create_nonexistent_mission(self):
        with self.db_client.session() as session:
            with self.assertRaisesRegex(ValueError, "Mission with ID 999"):
                MissionParticipantService(session).create(
                    self.dto(mission_id=MISSING_ID)
                )

        self.assertEqual(self.count(MissionParticipant), 2)

    def test_create_nonexistent_faction(self):
        with self.db_client.session() as session:
            with self.assertRaisesRegex(ValueError, "Faction with ID 999"):
                MissionParticipantService(session).create(
                    self.dto(faction_id=MISSING_ID)
                )

    def test_create_duplicate_faction_in_mission(self):
        with self.db_client.session() as session:
            with self.assertRaisesRegex(ValueError, "already takes part"):
                MissionParticipantService(session).create(self.dto(faction_id=1))

        self.assertEqual(self.count(MissionParticipant), 2)

    def test_same_faction_in_another_mission_is_allowed(self):
        with self.db_client.session() as session:
            participant = MissionParticipantService(session).create(
                self.dto(mission_id=2, faction_id=1)
            )

            self.assertEqual(participant.mission_id, 2)

    # Get
    def test_get(self):
        with self.db_client.session() as session:
            participant = MissionParticipantService(session).get(1)

            self.assertEqual(participant.faction.name, "Space Marines")

    def test_get_not_found(self):
        with self.db_client.session() as session:
            self.assertIsNone(MissionParticipantService(session).get(MISSING_ID))

    # List
    def test_list_by_mission(self):
        with self.db_client.session() as session:
            participants = MissionParticipantService(session).list_by_mission(1)

            self.assertEqual([p.id for p in participants], [1, 2])

    def test_list_by_mission_without_participants(self):
        with self.db_client.session() as session:
            self.assertEqual(MissionParticipantService(session).list_by_mission(2), [])

    def test_list_by_nonexistent_mission(self):
        with self.db_client.session() as session:
            with self.assertRaisesRegex(ValueError, "Mission with ID 999"):
                MissionParticipantService(session).list_by_mission(MISSING_ID)

    # Update
    def test_update_replaces_all_fields(self):
        with self.db_client.session() as session:
            MissionParticipantService(session).update(
                2, self.dto(mission_id=2, faction_id=3, team_number=None)
            )

        with self.db_client.session() as session:
            saved = session.get(MissionParticipant, 2)

            self.assertEqual(
                (saved.mission_id, saved.faction_id, saved.team_number),
                (2, 3, None),
            )

    def test_update_keeping_own_faction_is_not_a_duplicate(self):
        with self.db_client.session() as session:
            participant = MissionParticipantService(session).update(
                1, self.dto(faction_id=1, team_number=5)
            )

            self.assertEqual(participant.team_number, 5)

    def test_update_not_found(self):
        with self.db_client.session() as session:
            self.assertIsNone(
                MissionParticipantService(session).update(MISSING_ID, self.dto())
            )

    def test_update_nonexistent_mission(self):
        with self.db_client.session() as session:
            with self.assertRaisesRegex(ValueError, "Mission with ID 999"):
                MissionParticipantService(session).update(
                    1, self.dto(mission_id=MISSING_ID)
                )

    def test_update_nonexistent_faction(self):
        with self.db_client.session() as session:
            with self.assertRaisesRegex(ValueError, "Faction with ID 999"):
                MissionParticipantService(session).update(
                    1, self.dto(faction_id=MISSING_ID)
                )

    def test_update_duplicate_faction_in_mission(self):
        with self.db_client.session() as session:
            with self.assertRaisesRegex(ValueError, "already takes part"):
                MissionParticipantService(session).update(2, self.dto(faction_id=1))

    # Delete
    def test_delete_removes_participant_and_match_record(self):
        with self.db_client.session() as session:
            self.assertTrue(MissionParticipantService(session).delete(1))

        self.assertEqual(self.count(MissionParticipant), 1)
        self.assertEqual(self.count(MatchRecord), 0)

    def test_delete_not_found(self):
        with self.db_client.session() as session:
            self.assertFalse(MissionParticipantService(session).delete(MISSING_ID))

        self.assertEqual(self.count(MissionParticipant), 2)

    def test_deleting_mission_removes_its_participants(self):
        with self.db_client.session() as session:
            self.assertTrue(MissionService(session).delete(1))

        self.assertEqual(self.count(MissionParticipant), 0)
        self.assertEqual(self.count(MatchRecord), 0)
