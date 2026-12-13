"""Unit tests for MatchRecordDTO input validation.

Run from code/ with:
    python -m unittest tests.unit.test_match_record_dto -v
"""

import unittest

from src.models.enums import MatchResult
from src.schemas.match_record_dto import MatchRecordDTO
from tests.helpers.match_record_case import RECORDED_AT


class MatchRecordDTOTest(unittest.TestCase):
    def test_valid_input(self):
        dto = MatchRecordDTO.from_dict({"participant_id": 1, "result": "draw"})

        self.assertEqual(dto, MatchRecordDTO(1, MatchResult.DRAW, None))

    def test_recorded_at_is_converted_to_utc(self):
        dto = MatchRecordDTO.from_dict(
            {
                "participant_id": 1,
                "result": "victory",
                "recorded_at": "2026-01-01T14:00:00+02:00",
            }
        )

        self.assertEqual(dto.recorded_at, RECORDED_AT)

    def test_naive_recorded_at_is_taken_as_utc(self):
        dto = MatchRecordDTO.from_dict(
            {
                "participant_id": 1,
                "result": "victory",
                "recorded_at": "2026-01-01T12:00:00",
            }
        )

        self.assertEqual(dto.recorded_at, RECORDED_AT)

    def test_invalid_input(self):
        invalid_payloads = [
            {"result": "victory"},
            {"participant_id": 0, "result": "victory"},
            {"participant_id": "1", "result": "victory"},
            {"participant_id": True, "result": "victory"},
            {"participant_id": 1, "recorded_at": "2026-01-01T12:00:00"},
            {"participant_id": 1, "result": "win"},
            {"participant_id": 1, "result": "VICTORY"},
            {"participant_id": 1, "result": ["victory"]},
            {"participant_id": 1, "result": "draw", "recorded_at": "yesterday"},
            {"participant_id": 1, "result": "draw", "recorded_at": 1700000000},
        ]

        for payload in invalid_payloads:
            with self.subTest(payload=payload):
                with self.assertRaises(ValueError):
                    MatchRecordDTO.from_dict(payload)

    def test_invalid_result_message(self):
        with self.assertRaisesRegex(
            ValueError, "Result must be one of: victory, defeat, draw."
        ):
            MatchRecordDTO.from_dict({"participant_id": 1, "result": "win"})
