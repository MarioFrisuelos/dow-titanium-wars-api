"""Integration tests for PlayerService against an isolated SQLite database.

Run from code/ with:
    python -m unittest tests.integration.test_player_service -v
"""

from datetime import datetime, timezone

from sqlalchemy import delete
from sqlalchemy.exc import IntegrityError

from src.models import Faction, Leaderboard, Player
from src.services.player_service import PlayerService
from tests.helpers.player_case import (
    CREATED_AT,
    GABRIEL,
    MISSING_ID,
    VETERAN,
    WARBOSS,
    PlayerTestCase,
)


def as_utc(value: datetime) -> datetime:
    # SQLite returns naive datetimes; they are stored in UTC.
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


class PlayerServiceTest(PlayerTestCase):
    # Create
    def test_create(self):
        with self.db_client.session() as session:
            player = PlayerService(session).create(
                self.dto(email="c@example.com", preferred_faction_id=3)
            )
            player_id = player.id

        saved = self.saved(Player, player_id)

        self.assertEqual(saved.nickname, "Commissar")
        self.assertEqual(saved.email, "c@example.com")
        self.assertEqual(saved.preferred_faction_id, 3)
        self.assertTrue(saved.is_active)
        self.assertIsNotNone(saved.uuid)
        self.assertEqual(saved.created_at, saved.updated_at)

    def test_create_generates_unique_uuids(self):
        with self.db_client.session() as session:
            service = PlayerService(session)
            first = service.create(self.dto(nickname="One"))
            second = service.create(self.dto(nickname="Two"))

            self.assertNotEqual(first.uuid, second.uuid)

    def test_create_duplicate_nickname_ignores_case(self):
        for nickname in ["Gabriel", "GABRIEL", "gabriel"]:
            with self.subTest(nickname=nickname):
                with self.assertRaisesRegex(ValueError, "already taken"):
                    with self.db_client.session() as session:
                        PlayerService(session).create(self.dto(nickname=nickname))

        self.assertEqual(self.count(Player), 3)

    def test_create_duplicate_non_ascii_nickname(self):
        with self.db_client.session() as session:
            PlayerService(session).create(self.dto(nickname="Álvaro"))

        with self.assertRaisesRegex(ValueError, "already taken"):
            with self.db_client.session() as session:
                PlayerService(session).create(self.dto(nickname="ÁLVARO"))

    def test_create_duplicate_email(self):
        with self.assertRaisesRegex(ValueError, "already in use"):
            with self.db_client.session() as session:
                PlayerService(session).create(self.dto(email="gabriel@example.com"))

    def test_many_players_without_email(self):
        with self.db_client.session() as session:
            service = PlayerService(session)
            service.create(self.dto(nickname="One"))
            service.create(self.dto(nickname="Two"))

        self.assertEqual(self.count(Player), 5)

    def test_create_nonexistent_faction(self):
        with self.assertRaisesRegex(ValueError, "Faction with ID 999 does not exist"):
            with self.db_client.session() as session:
                PlayerService(session).create(self.dto(preferred_faction_id=MISSING_ID))

    def test_database_rejects_duplicate_nickname(self):
        """The unique index guards against writes that skip the service."""

        with self.assertRaises(IntegrityError):
            with self.db_client.session() as session:
                session.add(Player(nickname="gabriel"))

    # List
    def test_list_all(self):
        with self.db_client.session() as session:
            players = PlayerService(session).list_all()

            self.assertEqual([p.id for p in players], [GABRIEL, WARBOSS, VETERAN])

    def test_list_filtered_by_active(self):
        with self.db_client.session() as session:
            service = PlayerService(session)

            self.assertEqual(
                [p.id for p in service.list_all(is_active=True)],
                [GABRIEL, WARBOSS],
            )
            self.assertEqual(
                [p.id for p in service.list_all(is_active=False)],
                [VETERAN],
            )

    def test_list_with_pagination(self):
        with self.db_client.session() as session:
            service = PlayerService(session)

            self.assertEqual([p.id for p in service.list_all(limit=2)], [1, 2])
            self.assertEqual([p.id for p in service.list_all(offset=1)], [2, 3])
            self.assertEqual([p.id for p in service.list_all(limit=1, offset=1)], [2])

    def test_list_without_limit_returns_every_row(self):
        with self.db_client.session() as session:
            service = PlayerService(session)

            for number in range(150):
                service.create(self.dto(nickname=f"Player {number}"))

        with self.db_client.session() as session:
            self.assertEqual(len(PlayerService(session).list_all()), 153)

    def test_list_rejects_bad_pagination(self):
        with self.db_client.session() as session:
            service = PlayerService(session)

            with self.assertRaises(ValueError):
                service.list_all(limit=0)

            with self.assertRaises(ValueError):
                service.list_all(offset=-1)

    # Get
    def test_get(self):
        with self.db_client.session() as session:
            player = PlayerService(session).get(GABRIEL)

            self.assertEqual(player.nickname, "Gabriel")
            self.assertEqual(player.preferred_faction.name, "Space Marines")

    def test_get_not_found(self):
        with self.db_client.session() as session:
            self.assertIsNone(PlayerService(session).get(MISSING_ID))

    # Update
    def test_update_replaces_fields_and_keeps_identity(self):
        before = self.saved(Player, GABRIEL)

        with self.db_client.session() as session:
            PlayerService(session).update(
                GABRIEL,
                self.dto(nickname="Gabriel Angelos", is_active=False),
            )

        after = self.saved(Player, GABRIEL)

        self.assertEqual(after.nickname, "Gabriel Angelos")
        self.assertIsNone(after.email)
        self.assertIsNone(after.preferred_faction_id)
        self.assertFalse(after.is_active)
        self.assertEqual(after.uuid, before.uuid)
        self.assertEqual(as_utc(after.created_at), CREATED_AT)
        self.assertGreater(as_utc(after.updated_at), CREATED_AT)

    def test_update_keeps_own_nickname_and_email(self):
        with self.db_client.session() as session:
            updated = PlayerService(session).update(
                GABRIEL,
                self.dto(nickname="GABRIEL", email="gabriel@example.com"),
            )

            self.assertEqual(updated.nickname, "GABRIEL")

    def test_update_duplicate_nickname(self):
        with self.assertRaisesRegex(ValueError, "already taken"):
            with self.db_client.session() as session:
                PlayerService(session).update(WARBOSS, self.dto(nickname="gabriel"))

    def test_update_reactivates(self):
        with self.db_client.session() as session:
            PlayerService(session).update(
                VETERAN, self.dto(nickname="Veteran", is_active=True)
            )

        self.assertTrue(self.saved(Player, VETERAN).is_active)

    def test_update_not_found(self):
        with self.db_client.session() as session:
            self.assertIsNone(PlayerService(session).update(MISSING_ID, self.dto()))

    # Delete (retire)
    def test_delete_retires_and_keeps_row(self):
        with self.db_client.session() as session:
            self.assertTrue(PlayerService(session).delete(GABRIEL))

        saved = self.saved(Player, GABRIEL)

        self.assertFalse(saved.is_active)
        self.assertGreater(as_utc(saved.updated_at), CREATED_AT)
        self.assertEqual(self.count(Player), 3)

    def test_delete_already_retired(self):
        with self.db_client.session() as session:
            self.assertTrue(PlayerService(session).delete(VETERAN))

        self.assertEqual(as_utc(self.saved(Player, VETERAN).updated_at), CREATED_AT)

    def test_delete_not_found(self):
        with self.db_client.session() as session:
            self.assertFalse(PlayerService(session).delete(MISSING_ID))

    # Foreign keys
    def test_faction_delete_sets_preference_to_null(self):
        with self.db_client.session() as session:
            player = PlayerService(session).create(
                self.dto(nickname="Farseer", preferred_faction_id=3)
            )
            player_id = player.id

        # Factions are read-only in the app, so delete with SQL. Eldar's
        # leaderboard row has to go first (it restricts the delete).
        with self.db_client.session() as session:
            session.execute(delete(Leaderboard).where(Leaderboard.faction_id == 3))
            session.execute(delete(Faction).where(Faction.id == 3))

        self.assertIsNone(self.saved(Player, player_id).preferred_faction_id)

    def test_player_row_delete_is_restricted(self):
        """Players linked to missions cannot be removed with direct SQL."""

        with self.assertRaises(IntegrityError):
            with self.db_client.session() as session:
                session.execute(delete(Player).where(Player.id == GABRIEL))
