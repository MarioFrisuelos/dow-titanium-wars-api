"""Unit tests for PlayerDTO input validation.

Run from code/ with:
    python -m unittest tests.unit.test_player_dto -v
"""

import unittest

from src.schemas.player_dto import PlayerDTO, parse_optional_player_id


class PlayerDTOTest(unittest.TestCase):
    def test_valid_input(self):
        dto = PlayerDTO.from_dict(
            {
                "nickname": "  Gabriel  ",
                "email": "  Gabriel@Example.COM ",
                "preferred_faction_id": 2,
                "is_active": False,
            }
        )

        self.assertEqual(dto, PlayerDTO("Gabriel", "gabriel@example.com", 2, False))

    def test_optional_fields_default(self):
        dto = PlayerDTO.from_dict({"nickname": "Gabriel"})

        self.assertIsNone(dto.email)
        self.assertIsNone(dto.preferred_faction_id)
        self.assertTrue(dto.is_active)

    def test_empty_email_is_none(self):
        for email in ["", "   ", None]:
            with self.subTest(email=email):
                dto = PlayerDTO.from_dict({"nickname": "Gabriel", "email": email})

                self.assertIsNone(dto.email)

    def test_server_fields_are_ignored(self):
        dto = PlayerDTO.from_dict(
            {
                "nickname": "Gabriel",
                "id": 7,
                "uuid": "not-used",
                "created_at": "2020-01-01",
            }
        )

        self.assertEqual(dto, PlayerDTO("Gabriel"))

    def test_nickname_at_max_length(self):
        dto = PlayerDTO.from_dict({"nickname": "A" * 100})

        self.assertEqual(len(dto.nickname), 100)

    def test_invalid_input(self):
        cases = [
            ({}, "nickname must be a string"),
            ({"nickname": 5}, "nickname must be a string"),
            ({"nickname": "   "}, "cannot be empty"),
            ({"nickname": "A" * 101}, "cannot exceed 100"),
            ({"nickname": "A", "email": 5}, "email must be a string"),
            ({"nickname": "A", "email": "not-an-email"}, "not a valid email"),
            ({"nickname": "A", "email": "a@b"}, "not a valid email"),
            ({"nickname": "A", "email": "a b@c.com"}, "not a valid email"),
            ({"nickname": "A", "email": "a@@c.com"}, "not a valid email"),
            (
                {"nickname": "A", "email": "a" * 250 + "@x.com"},
                "cannot exceed 255",
            ),
            ({"nickname": "A", "preferred_faction_id": 0}, "positive integer"),
            ({"nickname": "A", "preferred_faction_id": "1"}, "positive integer"),
            ({"nickname": "A", "preferred_faction_id": True}, "positive integer"),
            ({"nickname": "A", "is_active": "yes"}, "true or false"),
            ({"nickname": "A", "is_active": 1}, "true or false"),
            ({"nickname": "A", "is_active": None}, "true or false"),
        ]

        for payload, message in cases:
            with self.subTest(payload=payload):
                with self.assertRaisesRegex(ValueError, message):
                    PlayerDTO.from_dict(payload)


class ParseOptionalPlayerIdTest(unittest.TestCase):
    def test_valid(self):
        self.assertIsNone(parse_optional_player_id(None))
        self.assertEqual(parse_optional_player_id(3), 3)

    def test_invalid(self):
        for value in [0, -1, "1", True, 1.0]:
            with self.subTest(value=value):
                with self.assertRaisesRegex(ValueError, "Player ID must be"):
                    parse_optional_player_id(value)


if __name__ == "__main__":
    unittest.main()
