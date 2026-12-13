from uuid import uuid4

import pytest

from src.models.enums import FactionAlignment
from src.models.faction import Faction
from src.services.faction_service import FactionService


@pytest.fixture
def seeded_client(db_client):
    with db_client.session() as session:
        session.add_all(
            [
                Faction(
                    name="Space Marines",
                    alignment=FactionAlignment.IMPERIUM,
                    description="Angels of Death.",
                ),
                Faction(name="Orks", alignment=FactionAlignment.XENOS),
            ]
        )
    return db_client


def test_list_all_returns_factions_ordered_by_id(seeded_client):
    with seeded_client.session() as session:
        factions = FactionService(session).list_all()

        assert [f.name for f in factions] == ["Space Marines", "Orks"]


def test_get_by_uuid(seeded_client):
    with seeded_client.session() as session:
        service = FactionService(session)
        orks = service.get_by_name("Orks")

        assert service.get(orks.uuid).id == orks.id
        assert service.get(uuid4()) is None


def test_get_by_name_is_case_insensitive(seeded_client):
    with seeded_client.session() as session:
        service = FactionService(session)

        assert service.get_by_name("space marines").name == "Space Marines"
        assert service.get_by_name("Necrons") is None


def test_write_operations_are_not_supported(seeded_client):
    with seeded_client.session() as session:
        service = FactionService(session)

        with pytest.raises(NotImplementedError):
            service.create(None)
        with pytest.raises(NotImplementedError):
            service.update(uuid4(), None)
        with pytest.raises(NotImplementedError):
            service.delete(uuid4())
