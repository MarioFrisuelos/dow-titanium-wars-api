"""Integration tests for player_id on mission participants and match records.

Services and API controllers run against an isolated SQLite database.

Run from code/ with:
    python -m unittest tests.integration.test_player_links -v
"""

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError

from src.api.controllers import match_record_controller
from src.api.controllers import mission_participant_controller
from src.models import Leaderboard, MatchRecord, MissionParticipant
from src.models.enums import MatchResult
from src.schemas.match_record_dto import MatchRecordDTO
from src.schemas.mission_participant_dto import MissionParticipantDTO
from src.services.match_record_service import MatchRecordService
from src.services.mission_participant_service import MissionParticipantService
from src.services.player_service import PlayerService
from tests.helpers.player_case import (
    GABRIEL,
    MISSING_ID,
    VETERAN,
    WARBOSS,
    PlayerTestCase,
)


class ParticipantPlayerTest(PlayerTestCase):
    def create(self, **values):
        data = {"mission_id": 2, "faction_id": 3, "team_number": None}
        data.update(values)

        with self.db_client.session() as session:
            return (
                MissionParticipantService(session)
                .create(MissionParticipantDTO(**data))
                .id
            )

    def test_create_with_player(self):
        participant_id = self.create(player_id=WARBOSS)

        self.assertEqual(self.saved(MissionParticipant, participant_id).player_id, 2)

    def test_create_without_player(self):
        participant_id = self.create()

        self.assertIsNone(self.saved(MissionParticipant, participant_id).player_id)

    def test_create_nonexistent_player(self):
        with self.assertRaisesRegex(ValueError, "Player with ID 999 does not exist"):
            self.create(player_id=MISSING_ID)

    def test_create_retired_player(self):
        with self.assertRaisesRegex(ValueError, "retired"):
            self.create(player_id=VETERAN)

    def test_player_once_per_mission(self):
        with self.assertRaisesRegex(ValueError, "Player with ID 1 already takes part"):
            self.create(mission_id=1, player_id=GABRIEL)

    def test_same_player_in_another_mission(self):
        participant_id = self.create(player_id=GABRIEL)

        self.assertEqual(self.saved(MissionParticipant, participant_id).player_id, 1)

    def test_database_rejects_player_twice_in_mission(self):
        with self.assertRaises(IntegrityError):
            with self.db_client.session() as session:
                session.add(
                    MissionParticipant(mission_id=1, faction_id=3, player_id=GABRIEL)
                )

    def test_update_keeps_player_that_retired_since(self):
        with self.db_client.session() as session:
            PlayerService(session).delete(GABRIEL)

        with self.db_client.session() as session:
            updated = MissionParticipantService(session).update(
                1, MissionParticipantDTO(1, 1, 3, GABRIEL)
            )

            self.assertEqual(updated.team_number, 3)

    def test_update_player_also_updates_match_record(self):
        with self.db_client.session() as session:
            MissionParticipantService(session).update(
                1, MissionParticipantDTO(1, 1, 1, WARBOSS)
            )

        self.assertEqual(self.saved(MatchRecord, 1).player_id, WARBOSS)

        with self.db_client.session() as session:
            MissionParticipantService(session).update(
                1, MissionParticipantDTO(1, 1, 1, None)
            )

        self.assertIsNone(self.saved(MatchRecord, 1).player_id)

    def test_api_accepts_and_returns_player_id(self):
        result = mission_participant_controller.create_mission_participant(
            {"mission_id": 2, "faction_id": 3, "player_id": WARBOSS}
        )

        self.assertEqual(result["player_id"], WARBOSS)
        self.assertEqual(
            mission_participant_controller.get_mission_participant(1)["player_id"],
            GABRIEL,
        )

    def test_api_rejects_invalid_player_id(self):
        for player_id, status_code in [("x", 422), (0, 422), (MISSING_ID, 422)]:
            with self.subTest(player_id=player_id):
                with self.assertRaises(HTTPException) as context:
                    mission_participant_controller.create_mission_participant(
                        {"mission_id": 2, "faction_id": 3, "player_id": player_id}
                    )

                self.assertEqual(context.exception.status_code, status_code)


class MatchRecordPlayerTest(PlayerTestCase):
    def add_participant(self, player_id=None) -> int:
        with self.db_client.session() as session:
            return (
                MissionParticipantService(session)
                .create(MissionParticipantDTO(2, 3, None, player_id))
                .id
            )

    def test_create_copies_participant_player(self):
        participant_id = self.add_participant(player_id=WARBOSS)

        with self.db_client.session() as session:
            record = MatchRecordService(session).create(
                MatchRecordDTO(participant_id, MatchResult.DEFEAT)
            )
            record_id = record.id

        self.assertEqual(self.saved(MatchRecord, record_id).player_id, WARBOSS)

    def test_create_with_matching_player(self):
        participant_id = self.add_participant(player_id=WARBOSS)

        with self.db_client.session() as session:
            record = MatchRecordService(session).create(
                MatchRecordDTO(participant_id, MatchResult.DRAW, player_id=WARBOSS)
            )

            self.assertEqual(record.player_id, WARBOSS)

    def test_create_with_other_player_is_rejected(self):
        participant_id = self.add_participant(player_id=WARBOSS)

        with self.assertRaisesRegex(ValueError, "is not the player of participant"):
            with self.db_client.session() as session:
                MatchRecordService(session).create(
                    MatchRecordDTO(participant_id, MatchResult.DRAW, player_id=GABRIEL)
                )

    def test_create_player_when_participant_has_none_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "is not the player of participant"):
            with self.db_client.session() as session:
                MatchRecordService(session).create(
                    MatchRecordDTO(2, MatchResult.DEFEAT, player_id=WARBOSS)
                )

    def test_create_without_any_player(self):
        with self.db_client.session() as session:
            record = MatchRecordService(session).create(
                MatchRecordDTO(2, MatchResult.DEFEAT)
            )

            self.assertIsNone(record.player_id)

    def test_leaderboard_still_counts_by_faction(self):
        participant_id = self.add_participant(player_id=WARBOSS)

        with self.db_client.session() as session:
            MatchRecordService(session).create(
                MatchRecordDTO(participant_id, MatchResult.VICTORY)
            )

        with self.db_client.session() as session:
            entry = session.query(Leaderboard).filter_by(faction_id=3).one()

            self.assertEqual(entry.total_wins, 1)

    def test_update_follows_new_participant(self):
        participant_id = self.add_participant(player_id=WARBOSS)

        with self.db_client.session() as session:
            MatchRecordService(session).update(
                1, MatchRecordDTO(participant_id, MatchResult.DEFEAT)
            )

        self.assertEqual(self.saved(MatchRecord, 1).player_id, WARBOSS)

    def test_api_accepts_and_returns_player_id(self):
        participant_id = self.add_participant(player_id=WARBOSS)

        result = match_record_controller.create_match_record(
            {"participant_id": participant_id, "result": "victory", "player_id": 2}
        )

        self.assertEqual(result["player_id"], WARBOSS)
        self.assertEqual(
            match_record_controller.get_match_record(1)["player_id"], GABRIEL
        )

    def test_api_rejects_mismatched_player(self):
        with self.assertRaises(HTTPException) as context:
            match_record_controller.create_match_record(
                {"participant_id": 2, "result": "victory", "player_id": GABRIEL}
            )

        self.assertEqual(context.exception.status_code, 422)
