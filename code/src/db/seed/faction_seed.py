from sqlalchemy import select
from sqlalchemy.orm import Session

from src.models.enums import FactionAlignment
from src.models.faction import Faction

FACTIONS = [
    {
        "name": "Space Marines",
        "alignment": FactionAlignment.IMPERIUM,
        "description": "Genetically enhanced warriors of the Emperor.",
    },
    {
        "name": "Chaos Space Marines",
        "alignment": FactionAlignment.CHAOS,
        "description": "Traitor Space Marines devoted to Chaos.",
    },
    {
        "name": "Imperial Guard",
        "alignment": FactionAlignment.IMPERIUM,
        "description": "The vast armies of the Imperium.",
    },
    {
        "name": "Orks",
        "alignment": FactionAlignment.XENOS,
        "description": "Warlike alien hordes driven by battle.",
    },
    {
        "name": "Eldar",
        "alignment": FactionAlignment.XENOS,
        "description": "An ancient and highly advanced alien race.",
    },
    {
        "name": "Tau Empire",
        "alignment": FactionAlignment.XENOS,
        "description": "A civilization united by the Greater Good.",
    },
    {
        "name": "Necrons",
        "alignment": FactionAlignment.XENOS,
        "description": "Ancient mechanical warriors awakening from tomb worlds.",
    },
    {
        "name": "Dark Eldar",
        "alignment": FactionAlignment.XENOS,
        "description": "Cruel raiders from the city of Commorragh.",
    },
    {
        "name": "Sisters of Battle",
        "alignment": FactionAlignment.IMPERIUM,
        "description": "Devout warriors of the Adepta Sororitas.",
    },
    {
        "name": "Adeptus Mechanicus",
        "alignment": FactionAlignment.IMPERIUM,
        "description": "The machine-worshipping priesthood of Mars.",
    },
    {
        "name": "Tyranids",
        "alignment": FactionAlignment.XENOS,
        "description": "An extragalactic swarm that consumes all biological life.",
    },
    {
        "name": "Administratum",
        "alignment": FactionAlignment.IMPERIUM,
        "description": "The bureaucracy responsible for administering the Imperium.",
    },
]


def seed_factions(session: Session) -> int:
    """Insert missing factions into the database.

    Returns the number of new factions inserted.
    Does not commit the transaction.
    """

    existing_names = set(session.scalars(select(Faction.name)).all())

    new_factions = [
        Faction(
            name=data["name"],
            description=data["description"],
            alignment=data["alignment"],
        )
        for data in FACTIONS
        if data["name"] not in existing_names
    ]

    if not new_factions:
        return 0

    session.add_all(new_factions)
    session.flush()

    return len(new_factions)
