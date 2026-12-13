from datetime import datetime
from uuid import UUID

import click

from sqlalchemy.exc import SQLAlchemyError
from rich.console import Console

from src.db.factory import create_database_client
from src.services.campaign_service import CampaignService
from src.schemas.campaign_dto import CampaignDTO
from src.cli.display.campaign_display import CampaignDisplay

console = Console()


@click.group(invoke_without_command=True)
@click.pass_context
def campaign(ctx: click.Context) -> None:
    """Manage Dawn of War campaigns."""

    if ctx.invoked_subcommand is not None:
        return

    click.echo("\t\t++ DoW: Campaign MENU ++")
    click.echo("\tType one of the following options:\n")

    click.echo("\tCreate campaign >> campaign cre-campaign")
    click.echo("\tList campaigns >> campaign list-campaigns")
    click.echo("\tGet campaign >> campaign get-campaign {campaign-UUID}")
    click.echo("\tUpdate campaign >> campaign up-campaign {campaign-UUID}")
    click.echo("\tDelete campaign >> campaign de-campaign {campaign-UUID}")
    click.echo()


@campaign.command(name="cre-campaign")
def create_campaign() -> None:
    """Create a new campaign."""

    click.echo("\t++ War calls to us! Will you join, brother? ++\n")

    name = click.prompt(
        "Title of the campaign",
        prompt_suffix=" >> ",
    )

    description = click.prompt(
        "Lore of the campaign",
        default="",
        show_default=False,
        prompt_suffix=" >> ",
    )

    date_type = click.DateTime(
        formats=[
            "%Y-%m-%d",
            "%Y-%m-%d %H:%M:%S",
        ]
    )

    start_at_raw = click.prompt(
        "Starts at (YYYY-MM-DD, optional)",
        default="",
        show_default=False,
        prompt_suffix=" >> ",
    )

    ends_at_raw = click.prompt(
        "Ends at (YYYY-MM-DD, optional)",
        default="",
        show_default=False,
        prompt_suffix=" >> ",
    )

    # 1. Map and validate user input
    try:
        campaign_data = {
            "name": name,
            "description": description,
            "start_at": (
                date_type.convert(start_at_raw, None, None) if start_at_raw else None
            ),
            "ends_at": (
                date_type.convert(ends_at_raw, None, None) if ends_at_raw else None
            ),
        }

        campaign_dto = CampaignDTO.from_dict(campaign_data)
    except (ValueError, click.BadParameter) as error:
        raise click.ClickException(str(error)) from error

    # 2. Create database client
    db = None
    try:
        db = create_database_client()

        # 3. Open session and inject into service
        with db.session() as session:
            campaign_service = CampaignService(session)

            # 4. Execute business operation
            new_campaign = campaign_service.create(campaign_dto)

            # Build the table while the ORM object is attached.
            click.echo()
            result_table = CampaignDisplay.campaign_table(
                new_campaign,
                title="++ New campaign created ++\n",
            )

        # Display only after the transaction commits.
        console.print(result_table)
        click.echo()

    except SQLAlchemyError as error:
        raise click.ClickException(f"Database operation failed: {error}") from error

    finally:
        if db is not None:
            db.close()


@campaign.command(name="list-campaigns")
def list_campaigns() -> None:
    """Display all campaigns stored in the database."""

    click.echo("\t++ Record of all campaigns ++\n")

    db = None
    try:
        db = create_database_client()

        with db.session() as session:
            campaign_service = CampaignService(session)

            # Retrieve campaigns through the service.
            campaigns = campaign_service.list_all()

            # Handle an empty database.
            if not campaigns:
                click.echo("++ No campaigns found ++")
                return

            # Build the Rich table while the session is open.
            result_table = CampaignDisplay.campaigns_table(campaigns)

        # Display the table after exiting the session.
        console.print(result_table)
        click.echo()

    except SQLAlchemyError as error:
        raise click.ClickException(f"Database operation failed: {error}") from error

    finally:
        if db is not None:
            db.close()


@campaign.command(name="get-campaign")
@click.argument("campaign_uuid", type=click.UUID)
def get_campaign(campaign_uuid: UUID) -> None:
    """Display a campaign using its UUID."""

    click.echo("\t++ Retrieving Campaign Records ++\n")

    db = None
    try:
        db = create_database_client()

        with db.session() as session:
            campaign_service = CampaignService(session)

            # Retrieve campaign by UUID
            existing_campaign = campaign_service.get(campaign_uuid)

            if existing_campaign is None:
                raise click.ClickException(f"Campaign not found: {campaign_uuid}")

            # Build the table while the session is active
            result_table = CampaignDisplay.campaign_table(
                existing_campaign,
                title="Campaign Details",
            )

        # Display after successful database operation
        console.print(result_table)

    except SQLAlchemyError as error:
        raise click.ClickException(f"Database operation failed: {error}") from error

    finally:
        if db is not None:
            db.close()


@campaign.command(name="up-campaign")
@click.argument("campaign_uuid", type=click.UUID)
def update_campaign(campaign_uuid: UUID) -> None:
    """Update an existing campaign by UUID."""
    click.echo("\t++ Update Campaign Records ++\n")

    db = None

    try:
        db = create_database_client()

        # 1. Check that the campaign exists before asking for input.
        with db.session() as session:
            campaign_service = CampaignService(session)

            existing = campaign_service.get(campaign_uuid)

            if existing is None:
                raise click.ClickException(f"Campaign not found: {campaign_uuid}")

            # Copy values while the ORM object is attached.
            current = {
                "name": existing.name,
                "description": existing.description,
                "start_at": existing.start_at,
                "ends_at": existing.ends_at,
            }

        console.print("[cyan]Campaign found. Enter the updated values.[/cyan]")
        console.print(
            "Press Enter to keep a value, or '-' to clear " "an optional field.\n"
        )

        # 2. Prompt for updated information.
        name = click.prompt(
            "Title of the campaign",
            default=current["name"],
            show_default=True,
            prompt_suffix=" >> ",
        )

        description = click.prompt(
            "Lore of the campaign",
            default=current["description"] or "",
            show_default=False,
            prompt_suffix=" >> ",
        )

        date_type = click.DateTime(
            formats=[
                "%Y-%m-%d",
                "%Y-%m-%d %H:%M:%S",
            ]
        )

        def date_default(value: datetime | None) -> str:
            if value is None:
                return ""
            return value.strftime("%Y-%m-%d %H:%M:%S")

        start_at_raw = click.prompt(
            "Starts at (YYYY-MM-DD, optional)",
            default=date_default(current["start_at"]),
            show_default=False,
            prompt_suffix=" >> ",
        )

        ends_at_raw = click.prompt(
            "Ends at (YYYY-MM-DD, optional)",
            default=date_default(current["ends_at"]),
            show_default=False,
            prompt_suffix=" >> ",
        )

        # 3. Convert input into validated data.
        def parse_optional_date(raw: str) -> datetime | None:
            raw = raw.strip()

            if raw in ("", "-"):
                return None

            return date_type.convert(raw, None, None)

        try:
            campaign_data = {
                "name": name,
                "description": (None if description.strip() == "-" else description),
                "start_at": parse_optional_date(start_at_raw),
                "ends_at": parse_optional_date(ends_at_raw),
            }

            campaign_dto = CampaignDTO.from_dict(campaign_data)

        except (ValueError, click.BadParameter) as error:
            raise click.ClickException(str(error)) from error

        # 4. Update the campaign in a new transaction.
        with db.session() as session:
            campaign_service = CampaignService(session)

            updated = campaign_service.update(
                campaign_uuid,
                campaign_dto,
            )

            if updated is None:
                raise click.ClickException(
                    f"Campaign no longer exists: {campaign_uuid}"
                )

            result_table = CampaignDisplay.campaign_table(
                updated,
                title="Updated Campaign",
            )

        # 5. Display only after successful commit.
        console.print("\n[bold green]Campaign updated successfully![/bold green]\n")
        console.print(result_table)

    except SQLAlchemyError as error:
        raise click.ClickException(f"Database operation failed: {error}") from error

    finally:
        if db is not None:
            db.close()


@campaign.command(name="de-campaign")
@click.argument("campaign_uuid", type=click.UUID)
def delete_campaign(campaign_uuid: UUID) -> None:
    """Delete an existing campaign by UUID."""
    click.echo("\t++ Campaign Deletion Records ++\n")

    db = None

    try:
        db = create_database_client()

        # 1. Verify campaign exists and display its details.
        with db.session() as session:
            campaign_service = CampaignService(session)

            existing_campaign = campaign_service.get(campaign_uuid)

            if existing_campaign is None:
                raise click.ClickException(f"Campaign not found: {campaign_uuid}")

            campaign_name = existing_campaign.name

            result_table = CampaignDisplay.campaign_table(
                existing_campaign,
                title="Campaign to Delete",
            )

        console.print(result_table)

        # 2. Ask for confirmation before deleting.
        console.print(
            "\n[bold red]Warning:[/bold red] " "This operation cannot be undone.\n"
        )

        confirmed = click.confirm(
            f"Delete campaign '{campaign_name}'?",
            default=False,
        )

        if not confirmed:
            click.echo("\nCampaign deletion cancelled.")
            return

        # 3. Delete using a new database transaction.
        with db.session() as session:
            campaign_service = CampaignService(session)

            deleted = campaign_service.delete(campaign_uuid)

            if not deleted:
                raise click.ClickException(
                    f"Campaign no longer exists: {campaign_uuid}"
                )

        # 4. Display success only after the transaction commits.
        console.print("\n[bold green]Campaign deleted successfully![/bold green]")
        console.print(f"Deleted: {campaign_name}")

    except SQLAlchemyError as error:
        raise click.ClickException(f"Database operation failed: {error}") from error

    finally:
        if db is not None:
            db.close()
