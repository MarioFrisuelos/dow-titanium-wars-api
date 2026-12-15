from collections.abc import Sequence
from datetime import datetime, timezone

from rich.table import Table
from rich.text import Text

from src.cli.display.player_display import player_label
from src.models.match_record import MatchRecord

TIME_FORMAT = "%Y-%m-%d %H:%M UTC"


def format_recorded_at(recorded_at: datetime) -> str:
    """Show a recorded time in UTC; SQLite returns it without an offset."""

    if recorded_at.tzinfo is None:
        recorded_at = recorded_at.replace(tzinfo=timezone.utc)

    return recorded_at.astimezone(timezone.utc).strftime(TIME_FORMAT)


class MatchRecordDisplay:
    """Format match record information for terminal output."""

    @staticmethod
    def match_record_table(
        match_record: MatchRecord,
        title: str = "Match Record Details",
    ) -> Table:
        """Build a detailed table for one match record."""

        participant = match_record.participant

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

        table.add_row("ID", str(match_record.id))
        table.add_row("Participant ID", str(match_record.participant_id))
        table.add_row("Mission ID", str(participant.mission_id))
        table.add_row("Mission", str(participant.mission.name))
        table.add_row("Faction", Text(participant.faction.name))
        table.add_row(
            "Player",
            Text(f"{match_record.player.nickname} (ID {match_record.player_id})")
            if match_record.player is not None
            else "Not specified",
        )
        table.add_row("Result", match_record.result.value)
        table.add_row("Recorded at", format_recorded_at(match_record.recorded_at))

        return table

    @staticmethod
    def match_records_table(
        match_records: Sequence[MatchRecord],
    ) -> Table:
        """Build a compact table for multiple match records."""

        table = Table(
            title="Dawn of War Match Records",
            caption=f"{len(match_records)} match records",
        )

        table.add_column(
            "ID",
            justify="right",
            no_wrap=True,
        )
        table.add_column(
            "Participant",
            justify="right",
            no_wrap=True,
        )
        table.add_column(
            "Faction",
            max_width=30,
            overflow="ellipsis",
            no_wrap=True,
        )
        table.add_column(
            "Player",
            max_width=30,
            overflow="ellipsis",
            no_wrap=True,
        )
        table.add_column(
            "Result",
            no_wrap=True,
        )
        table.add_column(
            "Recorded at",
            no_wrap=True,
        )

        for match_record in match_records:
            table.add_row(
                str(match_record.id),
                str(match_record.participant_id),
                Text(match_record.participant.faction.name),
                Text(player_label(match_record.player)),
                match_record.result.value,
                format_recorded_at(match_record.recorded_at),
            )

        return table
