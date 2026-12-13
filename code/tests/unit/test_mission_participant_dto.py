"""Unit tests for MissionParticipantDTO input validation.

Run from code/ with:
    python -m unittest tests.unit.test_mission_participant_dto -v
"""

import unittest

from src.schemas.mission_participant_dto import MissionParticipantDTO


class MissionParticipantDTOTest(unittest.TestCase):
    def test_valid_input(self):
        dto = MissionParticipantDTO.from_dict(
            {"mission_id": 1, "faction_id": 2, "team_number": 3}
        )

        self.assertEqual(dto, MissionParticipantDTO(1, 2, 3))

    def test_team_number_is_optional(self):
        dto = MissionParticipantDTO.from_dict({"mission_id": 1, "faction_id": 2})

        self.assertIsNone(dto.team_number)

    def test_invalid_input(self):
        invalid_payloads = [
            {"faction_id": 1},
            {"mission_id": 0, "faction_id": 1},
            {"mission_id": "1", "faction_id": 1},
            {"mission_id": True, "faction_id": 1},
            {"mission_id": 1},
            {"mission_id": 1, "faction_id": -1},
            {"mission_id": 1, "faction_id": 1, "team_number": 0},
            {"mission_id": 1, "faction_id": 1, "team_number": "A"},
        ]

        for payload in invalid_payloads:
            with self.subTest(payload=payload):
                with self.assertRaises(ValueError):
                    MissionParticipantDTO.from_dict(payload)
