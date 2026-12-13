"""Integration tests for MatchRecordService.

The service runs against an isolated SQLite database.

Run from code/ with:
    python -m unittest tests.integration.test_match_record_service -v
"""

from datetime import datetime, timezone

from src.models import (
    MatchRecord,
    MissionParticipant,
)
from src.models.enums import MatchResult
from src.services.match_record_service import MatchRecordService
from src.services.mission_participant_service import MissionParticipantService
from src.services.mission_service import MissionService
from tests.helpers.match_record_case import MISSING_ID, RECORDED_AT, MatchRecordTestCase


class MatchRecordServiceTest(MatchRecordTestCase):
    # Create
    def test_create(self):
        before = datetime.now(timezone.utc)

        with self.db_client.session() as session:
            match_record = MatchRecordService(session).create(self.dto())
            match_record_id = match_record.id

        saved = self.saved(match_record_id)

        self.assertEqual((saved.participant_id, saved.result), (2, MatchResult.DEFEAT))
        self.assertGreaterEqual(
            saved.recorded_at.replace(tzinfo=timezone.utc),
            before.replace(microsecond=0),
        )

    def test_create_with_recorded_at(self):
        with self.db_client.session() as session:
            match_record = MatchRecordService(session).create(
                self.dto(recorded_at=RECORDED_AT)
            )
            match_record_id = match_record.id

        self.assertEqual(
            self.saved(match_record_id).recorded_at.replace(tzinfo=timezone.utc),
            RECORDED_AT,
        )

    def test_create_nonexistent_participant(self):
        with self.db_client.session() as session:
            with self.assertRaisesRegex(ValueError, "Participant with ID 999"):
                MatchRecordService(session).create(
                    self.dto(participant_id=MISSING_ID)
                )

        self.assertEqual(self.count(MatchRecord), 1)

    def test_create_duplicate(self):
        with self.db_client.session() as session:
            with self.assertRaisesRegex(ValueError, "already has a match record"):
                MatchRecordService(session).create(self.dto(participant_id=1))

        self.assertEqual(self.count(MatchRecord), 1)

    # Get
    def test_get(self):
        with self.db_client.session() as session:
            match_record = MatchRecordService(session).get(1)

            self.assertEqual(match_record.result, MatchResult.VICTORY)
            self.assertEqual(match_record.participant.faction.name, "Space Marines")

    def test_get_not_found(self):
        with self.db_client.session() as session:
            self.assertIsNone(MatchRecordService(session).get(MISSING_ID))

    # List
    def test_list_by_mission(self):
        with self.db_client.session() as session:
            MatchRecordService(session).create(self.dto(participant_id=2))
            MatchRecordService(session).create(self.dto(participant_id=3))

        with self.db_client.session() as session:
            match_records = MatchRecordService(session).list_by_mission(1)

            self.assertEqual([r.participant_id for r in match_records], [1, 2])

    def test_list_by_mission_without_match_records(self):
        with self.db_client.session() as session:
            self.assertEqual(MatchRecordService(session).list_by_mission(2), [])

    def test_list_by_nonexistent_mission(self):
        with self.db_client.session() as session:
            with self.assertRaisesRegex(ValueError, "Mission with ID 999"):
                MatchRecordService(session).list_by_mission(MISSING_ID)

    def test_list_by_participant(self):
        with self.db_client.session() as session:
            service = MatchRecordService(session)

            self.assertEqual([r.id for r in service.list_by_participant(1)], [1])
            self.assertEqual(service.list_by_participant(2), [])

    def test_list_by_nonexistent_participant(self):
        with self.db_client.session() as session:
            with self.assertRaisesRegex(ValueError, "Participant with ID 999"):
                MatchRecordService(session).list_by_participant(MISSING_ID)

    # Update
    def test_update_replaces_participant_and_result(self):
        with self.db_client.session() as session:
            MatchRecordService(session).update(
                1, self.dto(participant_id=3, result=MatchResult.DRAW)
            )

        saved = self.saved(1)

        self.assertEqual((saved.participant_id, saved.result), (3, MatchResult.DRAW))

    def test_update_without_recorded_at_keeps_it(self):
        with self.db_client.session() as session:
            MatchRecordService(session).update(1, self.dto(participant_id=1))

        self.assertEqual(
            self.saved(1).recorded_at.replace(tzinfo=timezone.utc), RECORDED_AT
        )

    def test_update_with_recorded_at(self):
        new_time = datetime(2026, 2, 1, 8, 30, tzinfo=timezone.utc)

        with self.db_client.session() as session:
            MatchRecordService(session).update(
                1, self.dto(participant_id=1, recorded_at=new_time)
            )

        self.assertEqual(
            self.saved(1).recorded_at.replace(tzinfo=timezone.utc), new_time
        )

    def test_update_keeping_own_participant_is_not_a_duplicate(self):
        with self.db_client.session() as session:
            match_record = MatchRecordService(session).update(
                1, self.dto(participant_id=1, result=MatchResult.DEFEAT)
            )

            self.assertEqual(match_record.result, MatchResult.DEFEAT)

    def test_update_not_found(self):
        with self.db_client.session() as session:
            self.assertIsNone(MatchRecordService(session).update(MISSING_ID, self.dto()))

    def test_update_nonexistent_participant(self):
        with self.db_client.session() as session:
            with self.assertRaisesRegex(ValueError, "Participant with ID 999"):
                MatchRecordService(session).update(
                    1, self.dto(participant_id=MISSING_ID)
                )

    def test_update_duplicate(self):
        with self.db_client.session() as session:
            MatchRecordService(session).create(self.dto(participant_id=2))

        with self.db_client.session() as session:
            with self.assertRaisesRegex(ValueError, "already has a match record"):
                MatchRecordService(session).update(1, self.dto(participant_id=2))

    # Delete
    def test_delete(self):
        with self.db_client.session() as session:
            self.assertTrue(MatchRecordService(session).delete(1))

        self.assertEqual(self.count(MatchRecord), 0)
        self.assertEqual(self.count(MissionParticipant), 3)

    def test_delete_not_found(self):
        with self.db_client.session() as session:
            self.assertFalse(MatchRecordService(session).delete(MISSING_ID))

        self.assertEqual(self.count(MatchRecord), 1)

    def test_deleting_participant_removes_its_match_record(self):
        with self.db_client.session() as session:
            self.assertTrue(MissionParticipantService(session).delete(1))

        self.assertEqual(self.count(MatchRecord), 0)

    def test_deleting_mission_removes_its_match_records(self):
        with self.db_client.session() as session:
            self.assertTrue(MissionService(session).delete(1))

        self.assertEqual(self.count(MatchRecord), 0)
