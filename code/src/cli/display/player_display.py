from collections.abc import Sequence
from datetime import datetime, timezone

from rich.table import Table
from rich.text import Text

from src.models.player import Player

TIME_FORMAT = "%Y-%m-%d %H:%M UTC"


def format_utc(value: datetime) -> str:
    """Show a time in UTC; SQLite returns it without an offset."""

    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)

    return value.astimezone(timezone.utc).strftime(TIME_FORMAT)


def player_label(player: Player | None) -> str:
    """Short label for a linked player, used by other domains' tables."""

    if player is None:
        return "-"

    return player.nickname


class PlayerDisplay:
    """Format player information for terminal output."""

    @staticmethod
    def player_table(
        player: Player,
        title: str = "Player Details",
    ) -> Table:
        """Build a detailed table for one player."""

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

        faction = player.preferred_faction

        table.add_row("ID", str(player.id))
        table.add_row("UUID", str(player.uuid))
        table.add_row("Nickname", Text(player.nickname))
        table.add_row("Email", Text(player.email or "Not specified"))
        table.add_row(
            "Preferred faction",
            (
                Text(f"{faction.name} (ID {faction.id})")
                if faction is not None
                else "Not specified"
            ),
        )
        table.add_row("Active", "yes" if player.is_active else "no (retired)")
        table.add_row("Created at", format_utc(player.created_at))
        table.add_row("Updated at", format_utc(player.updated_at))

        return table

    @staticmethod
    def players_table(
        players: Sequence[Player],
    ) -> Table:
        """Build a compact table for multiple players."""

        table = Table(
            title="Dawn of War Players",
            caption=f"{len(players)} players",
        )

        table.add_column(
            "ID",
            justify="right",
            no_wrap=True,
        )
        table.add_column(
            "Nickname",
            max_width=30,
            overflow="ellipsis",
            no_wrap=True,
        )
        table.add_column(
            "Email",
            max_width=30,
            overflow="ellipsis",
            no_wrap=True,
        )
        table.add_column(
            "Preferred faction",
            max_width=30,
            overflow="ellipsis",
            no_wrap=True,
        )
        table.add_column(
            "Active",
            no_wrap=True,
        )

        for player in players:
            faction = player.preferred_faction

            table.add_row(
                str(player.id),
                Text(player.nickname),
                Text(player.email or "-"),
                Text(faction.name) if faction is not None else "-",
                "yes" if player.is_active else "no",
            )

        return table
