from collections.abc import Sequence

from rich.table import Table
from rich.text import Text

from src.models.faction import Faction


class FactionDisplay:
    """Format faction information for terminal output."""

    @staticmethod
    def faction_table(
        faction: Faction,
        title: str = "Faction Details",
    ) -> Table:
        """Build a detailed table for one faction."""

        table = Table(title=title)

        table.add_column(
            "Field",
            style="bold cyan",
            no_wrap=True,
        )

        table.add_column(
            "Value",
            overflow="fold",
        )

        table.add_row("ID", str(faction.id))
        table.add_row("UUID", str(faction.uuid))
        table.add_row("Name", Text(faction.name))
        table.add_row("Alignment", faction.alignment.value)
        table.add_row(
            "Description",
            Text(faction.description or "No description"),
        )

        return table

    @staticmethod
    def factions_table(
        factions: Sequence[Faction],
    ) -> Table:
        """Build a compact table of multiple factions."""

        table = Table(
            title="Dawn of War Factions",
            caption=f"{len(factions)} factions at war",
        )

        table.add_column(
            "ID",
            justify="right",
            no_wrap=True,
        )

        table.add_column(
            "UUID",
            justify="left",
            no_wrap=True,
        )

        table.add_column(
            "Name",
            max_width=30,
            overflow="ellipsis",
            no_wrap=True,
        )

        table.add_column(
            "Alignment",
            no_wrap=True,
        )

        table.add_column(
            "Description",
            max_width=40,
            overflow="ellipsis",
            no_wrap=True,
        )

        for faction in factions:
            table.add_row(
                str(faction.id),
                str(faction.uuid),
                Text(faction.name),
                faction.alignment.value,
                Text(faction.description or "No description"),
            )

        return table
