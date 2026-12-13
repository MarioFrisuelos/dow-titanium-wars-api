from collections.abc import Sequence

from rich.table import Table
from rich.text import Text

from src.models.mission import Mission


class MissionDisplay:
    """Format mission information for terminal output."""

    @staticmethod
    def mission_table(
        mission: Mission,
        title: str = "Mission Details",
    ) -> Table:
        """Build a detailed table for one mission."""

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

        table.add_row("ID", str(mission.id))
        table.add_row("Campaign ID", str(mission.campaign_id))
        table.add_row("Name", Text(mission.name))
        table.add_row(
            "Objective",
            Text(mission.description_objective),
        )
        table.add_row(
            "Sequence Number",
            str(mission.sequence_number),
        )
        table.add_row(
            "Environment",
            mission.environment_type.value,
        )
        table.add_row(
            "Status",
            mission.status.value,
        )
        table.add_row(
            "Outcome",
            mission.outcome_description or "Not specified",
        )

        return table

    @staticmethod
    def missions_table(
        missions: Sequence[Mission],
    ) -> Table:
        """Build a compact table for multiple missions."""

        table = Table(
            title="Dawn of War Missions",
            caption=f"{len(missions)} missions",
        )

        table.add_column(
            "ID",
            justify="right",
            no_wrap=True,
        )
        table.add_column(
            "Campaign",
            justify="right",
            no_wrap=True,
        )
        table.add_column(
            "Seq.",
            justify="right",
            no_wrap=True,
        )
        table.add_column(
            "Name",
            max_width=30,
            overflow="ellipsis",
            no_wrap=True,
        )
        table.add_column(
            "Objective",
            max_width=40,
            overflow="ellipsis",
            no_wrap=True,
        )
        table.add_column(
            "Environment",
            no_wrap=True,
        )
        table.add_column(
            "Status",
            no_wrap=True,
        )

        for mission in missions:
            table.add_row(
                str(mission.id),
                str(mission.campaign_id),
                str(mission.sequence_number),
                Text(mission.name),
                Text(mission.description_objective),
                mission.environment_type.value,
                mission.status.value,
            )

        return table
