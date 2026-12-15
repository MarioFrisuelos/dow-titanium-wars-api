from collections.abc import Sequence

from rich.table import Table
from rich.text import Text

from src.cli.display.player_display import player_label
from src.models.mission_participant import MissionParticipant


class MissionParticipantDisplay:
    """Format mission participant information for terminal output."""

    @staticmethod
    def participant_table(
        participant: MissionParticipant,
        title: str = "Participant Details",
    ) -> Table:
        """Build a detailed table for one participant."""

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

        table.add_row("ID", str(participant.id))
        table.add_row("Mission ID", str(participant.mission_id))
        table.add_row("Mission", str(participant.mission.name))
        table.add_row("Faction ID", str(participant.faction_id))
        table.add_row("Faction", Text(participant.faction.name))
        table.add_row(
            "Team",
            str(participant.team_number)
            if participant.team_number is not None
            else "Not specified",
        )
        table.add_row(
            "Player",
            Text(f"{participant.player.nickname} (ID {participant.player_id})")
            if participant.player is not None
            else "Not specified",
        )
        table.add_row(
            "Result",
            participant.match_record.result.value
            if participant.match_record is not None
            else "Not recorded",
        )

        return table

    @staticmethod
    def participants_table(
        participants: Sequence[MissionParticipant],
    ) -> Table:
        """Build a compact table for multiple participants."""

        table = Table(
            title="Dawn of War Mission Participants",
            caption=f"{len(participants)} participants",
        )

        table.add_column(
            "ID",
            justify="right",
            no_wrap=True,
        )
        table.add_column(
            "Mission",
            justify="right",
            no_wrap=True,
        )
        table.add_column(
            "Mission Name",
            justify="left",
            no_wrap=True,
        )
        table.add_column(
            "Faction",
            max_width=30,
            overflow="ellipsis",
            no_wrap=True,
        )
        table.add_column(
            "Team",
            justify="right",
            no_wrap=True,
        )
        table.add_column(
            "Player",
            max_width=30,
            overflow="ellipsis",
            no_wrap=True,
        )

        for participant in participants:
            table.add_row(
                str(participant.id),
                str(participant.mission_id),
                str(participant.mission.name),
                Text(participant.faction.name),
                str(participant.team_number)
                if participant.team_number is not None
                else "-",
                Text(player_label(participant.player)),
            )

        return table
