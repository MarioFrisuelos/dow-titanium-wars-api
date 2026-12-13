from collections.abc import Sequence
from datetime import datetime

from rich.table import Table
from rich.text import Text

from src.models.campaign import Campaign


class CampaignDisplay:
    """Format campaign information for terminal output."""

    @staticmethod
    def campaign_table(
        campaign: Campaign,
        title: str = "Campaign Details",
    ) -> Table:
        """Build a detailed table for one campaign."""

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

        table.add_row("ID", str(campaign.id))
        table.add_row("UUID", str(campaign.uuid))
        table.add_row("Name", Text(campaign.name))

        table.add_row(
            "Description",
            Text(campaign.description or "No description"),
        )

        table.add_row(
            "Created At",
            CampaignDisplay._format_date(campaign.created_at),
        )

        table.add_row(
            "Start At",
            CampaignDisplay._format_date(campaign.start_at),
        )

        table.add_row(
            "Ends At",
            CampaignDisplay._format_date(campaign.ends_at),
        )

        return table

    @staticmethod
    def campaigns_table(
        campaigns: Sequence[Campaign],
    ) -> Table:
        """Build a compact table of multiple campaigns."""

        table = Table(
            title="Dawn of War Campaigns",
            caption=f"{len(campaigns)} campaigns on course",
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
            "Description",
            width=30,
            overflow="ellipsis",
            no_wrap=True,
        )

        table.add_column(
            "Start",
            no_wrap=True,
        )

        table.add_column(
            "End",
            no_wrap=True,
        )

        for campaign in campaigns:
            table.add_row(
                str(campaign.id),
                str(campaign.uuid),
                Text(campaign.name),
                Text(campaign.description or "No description"),
                CampaignDisplay._format_short_date(campaign.start_at),
                CampaignDisplay._format_short_date(campaign.ends_at),
            )

        return table

    @staticmethod
    def _format_date(value: datetime | None) -> str:
        """Format datetime values for detailed output."""
        if value is None:
            return "Not specified"

        return value.strftime("%Y-%m-%d %H:%M:%S")

    @staticmethod
    def _format_short_date(value: datetime | None) -> str:
        """Format dates for compact table output."""
        if value is None:
            return "-"

        return value.strftime("%Y-%m-%d")
