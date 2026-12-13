from collections.abc import Sequence
from datetime import datetime, timezone

from rich.table import Table
from rich.text import Text

from src.models.leaderboard import Leaderboard

TIME_FORMAT = "%Y-%m-%d %H:%M UTC"


def format_last_updated(last_updated: datetime) -> str:
    """Show a last updated time in UTC; SQLite returns it without an offset."""

    if last_updated.tzinfo is None:
        last_updated = last_updated.replace(tzinfo=timezone.utc)

    return last_updated.astimezone(timezone.utc).strftime(TIME_FORMAT)


class LeaderboardDisplay:
    """Format leaderboard information for terminal output."""

    @staticmethod
    def leaderboard_table(
        ranking: Sequence[tuple[int, Leaderboard]],
    ) -> Table:
        """Build a compact table of ranked leaderboard entries."""

        table = Table(
            title="Dawn of War Leaderboard",
            caption=f"{len(ranking)} factions ranked",
        )

        table.add_column(
            "Pos",
            justify="right",
            min_width=3,
            no_wrap=True,
        )
        table.add_column(
            "Faction ID",
            justify="right",
            no_wrap=True,
        )
        table.add_column(
            "Faction",
            min_width=19,
            max_width=20,
            overflow="ellipsis",
            no_wrap=True,
        )
        table.add_column(
            "Wins",
            justify="right",
            min_width=4,
            no_wrap=True,
        )
        table.add_column(
            "Losses",
            justify="right",
            min_width=6,
            no_wrap=True,
        )
        table.add_column(
            "Win %",
            justify="right",
            min_width=6,
            no_wrap=True,
        )
        table.add_column(
            "Loss %",
            justify="right",
            min_width=6,
            no_wrap=True,
        )
        table.add_column(
            "Last updated",
            no_wrap=True,
        )

        for position, entry in ranking:
            table.add_row(
                str(position),
                str(entry.faction_id),
                Text(entry.faction.name),
                str(entry.total_wins),
                str(entry.total_losses),
                f"{entry.win_rate:.2f}",
                f"{entry.loss_rate:.2f}",
                format_last_updated(entry.last_updated),
            )

        return table
