import click
from rich.console import Console
from sqlalchemy.exc import SQLAlchemyError

from src.cli.display.mission_display import MissionDisplay
from src.db.factory import create_database_client
from src.models.enums import EnvironmentType
from src.repositories.campaign_repository import CampaignRepository
from src.schemas.mission_dto import MissionDTO
from src.services.mission_service import MissionService

console = Console()


@click.group(invoke_without_command=True)
@click.pass_context
def missions(ctx: click.Context) -> None:
    """Manage Dawn of War campaign missions."""

    if ctx.invoked_subcommand is not None:
        return

    click.echo("\t\t++ DoW: Missions MENU ++")
    click.echo("\tType one of the following options:\n")

    click.echo("\tCreate mission >> missions cre-mission")
    click.echo("\tList missions >> missions list-missions")
    click.echo("\tGet mission >> missions get-mission {mission-ID}")
    click.echo("\tUpdate mission >> missions up-mission {mission-ID}")
    click.echo("\tDelete mission >> missions de-mission {mission-ID}")
    click.echo()


def prompt_mission_data(
    campaign_id: int,
    current: dict | None = None,
) -> MissionDTO:
    """Prompt for mission data and validate it.

    When current is supplied, its values are used as defaults.
    """

    current = current or {}

    name = click.prompt(
        "Mission name",
        default=current.get("name"),
        show_default=bool(current),
        prompt_suffix=" >> ",
    )

    description = click.prompt(
        "Mission objective",
        default=current.get("description_objective"),
        show_default=False,
        prompt_suffix=" >> ",
    )

    sequence_number = click.prompt(
        "Sequence number",
        type=click.IntRange(min=1),
        default=current.get("sequence_number"),
        show_default=bool(current),
        prompt_suffix=" >> ",
    )

    environment_choices = [environment.value for environment in EnvironmentType]

    environment = click.prompt(
        "Environment",
        type=click.Choice(
            environment_choices,
            case_sensitive=False,
        ),
        default=current.get("environment_type"),
        show_default=bool(current),
        prompt_suffix=" >> ",
    )

    try:
        return MissionDTO.from_dict(
            {
                "campaign_id": campaign_id,
                "name": name,
                "description_objective": description,
                "sequence_number": sequence_number,
                "environment_type": environment,
            }
        )
    except ValueError as error:
        raise click.ClickException(str(error)) from error


@missions.command(name="cre-mission")
def create_mission() -> None:
    """Create a mission belonging to an existing campaign."""

    click.echo("\t++ A new mission awaits, brother! ++\n")

    db = None

    try:
        db = create_database_client()

        campaign_id = click.prompt(
            "Campaign ID",
            type=click.IntRange(min=1),
            prompt_suffix=" >> ",
        )

        # Verify the parent campaign before requesting mission details.
        with db.session() as session:
            campaign_repository = CampaignRepository(session)

            existing_campaign = campaign_repository.get_by_id(campaign_id)

            if existing_campaign is None:
                raise click.ClickException(
                    f"Campaign with ID {campaign_id} does not exist."
                )

            campaign_name = existing_campaign.name

        console.print(f"\n[green]Campaign found:[/green] {campaign_name}\n")

        mission_dto = prompt_mission_data(
            campaign_id=campaign_id,
        )

        with db.session() as session:
            mission_service = MissionService(session)

            new_mission = mission_service.create(mission_dto)

            result_table = MissionDisplay.mission_table(
                new_mission,
                title="New Mission",
            )

        console.print("\n[bold green]Mission created successfully![/bold green]\n")
        console.print(result_table)

    except ValueError as error:
        raise click.ClickException(str(error)) from error

    except SQLAlchemyError as error:
        raise click.ClickException(f"Database operation failed: {error}") from error

    finally:
        if db is not None:
            db.close()


@missions.command(name="get-mission")
@click.argument("mission_id", type=click.IntRange(min=1))
def get_mission(mission_id: int) -> None:
    """Retrieve a mission by its integer ID."""

    click.echo("\t++ Retrieving Mission Records ++\n")

    db = None

    try:
        db = create_database_client()

        with db.session() as session:
            mission_service = MissionService(session)

            existing_mission = mission_service.get_by_id(mission_id)

            if existing_mission is None:
                raise click.ClickException(
                    f"Mission with ID {mission_id} does not exist."
                )

            result_table = MissionDisplay.mission_table(
                existing_mission,
                title="Mission Details",
            )

        console.print(result_table)

    except SQLAlchemyError as error:
        raise click.ClickException(f"Database operation failed: {error}") from error

    finally:
        if db is not None:
            db.close()


@missions.command(name="list-missions")
@click.option(
    "--campaign-id",
    type=click.IntRange(min=1),
    default=None,
    help="Only list missions belonging to this campaign.",
)
def list_missions(campaign_id: int | None) -> None:
    """Display missions, optionally filtered by campaign."""

    click.echo("\t++ Record of all missions ++\n")

    db = None

    try:
        db = create_database_client()

        with db.session() as session:
            mission_service = MissionService(session)

            if campaign_id is None:
                mission_list = mission_service.list_all()
            else:
                mission_list = mission_service.list_by_campaign(campaign_id)

            if not mission_list:
                click.echo("No missions found.")
                return

            # Ensure deterministic ordering, including branches.
            mission_list = sorted(
                mission_list,
                key=lambda m: (
                    m.campaign_id,
                    m.sequence_number,
                    m.id,
                ),
            )

            result_table = MissionDisplay.missions_table(mission_list)

        console.print(result_table)

    except SQLAlchemyError as error:
        raise click.ClickException(f"Database operation failed: {error}") from error

    finally:
        if db is not None:
            db.close()


@missions.command(name="up-mission")
@click.argument("mission_id", type=click.IntRange(min=1))
def update_mission(mission_id: int) -> None:
    """Update an existing mission."""

    click.echo("\t++ Update Mission Records ++\n")

    db = None

    try:
        db = create_database_client()

        # Fetch current mission details.
        with db.session() as session:
            mission_service = MissionService(session)

            existing_mission = mission_service.get_by_id(mission_id)

            if existing_mission is None:
                raise click.ClickException(
                    f"Mission with ID {mission_id} does not exist."
                )

            # Preserve the campaign relationship.
            campaign_id = existing_mission.campaign_id

            current = {
                "name": existing_mission.name,
                "description_objective": (existing_mission.description_objective),
                "sequence_number": existing_mission.sequence_number,
                "environment_type": (existing_mission.environment_type.value),
            }

        console.print("[cyan]Mission found. Enter updated values.[/cyan]")
        console.print("Press Enter to keep the existing value.\n")

        mission_dto = prompt_mission_data(
            campaign_id=campaign_id,
            current=current,
        )

        # Perform the update in a new transaction.
        with db.session() as session:
            mission_service = MissionService(session)

            updated_mission = mission_service.update(
                mission_id,
                mission_dto,
            )

            if updated_mission is None:
                raise click.ClickException(f"Mission no longer exists: {mission_id}")

            result_table = MissionDisplay.mission_table(
                updated_mission,
                title="Updated Mission",
            )

        console.print("\n[bold green]Mission updated successfully![/bold green]\n")
        console.print(result_table)

    except ValueError as error:
        raise click.ClickException(str(error)) from error

    except SQLAlchemyError as error:
        raise click.ClickException(f"Database operation failed: {error}") from error

    finally:
        if db is not None:
            db.close()


@missions.command(name="de-mission")
@click.argument("mission_id", type=click.IntRange(min=1))
def delete_mission(mission_id: int) -> None:
    """Delete a mission by its integer ID."""

    click.echo("\t++ Mission Deletion Records ++\n")

    db = None

    try:
        db = create_database_client()

        # Retrieve and display the mission first.
        with db.session() as session:
            mission_service = MissionService(session)

            existing_mission = mission_service.get_by_id(mission_id)

            if existing_mission is None:
                raise click.ClickException(
                    f"Mission with ID {mission_id} does not exist."
                )

            mission_name = existing_mission.name

            result_table = MissionDisplay.mission_table(
                existing_mission,
                title="Mission to Delete",
            )

        console.print(result_table)

        console.print(
            "\n[bold red]Warning:[/bold red] "
            "Deleting this mission may also delete "
            "its participants and battle records.\n"
        )

        confirmed = click.confirm(
            f"Delete mission '{mission_name}'?",
            default=False,
        )

        if not confirmed:
            click.echo("\nMission deletion cancelled.")
            return

        # Delete in a separate transaction.
        with db.session() as session:
            mission_service = MissionService(session)

            deleted = mission_service.delete(mission_id)

            if not deleted:
                raise click.ClickException(f"Mission no longer exists: {mission_id}")

        console.print("\n[bold green]Mission deleted successfully![/bold green]")
        console.print(f"Deleted: {mission_name}")

    except SQLAlchemyError as error:
        raise click.ClickException(f"Database operation failed: {error}") from error

    finally:
        if db is not None:
            db.close()
