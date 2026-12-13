from uuid import UUID

import click

from sqlalchemy.exc import SQLAlchemyError
from rich.console import Console

from src.cli.display.faction_display import FactionDisplay
from src.db.factory import create_database_client
from src.models.faction import Faction
from src.services.faction_service import FactionService

console = Console()


@click.group(invoke_without_command=True)
@click.pass_context
def factions(ctx: click.Context) -> None:
    """Manage Dawn of War factions."""

    if ctx.invoked_subcommand is not None:
        return

    click.echo("\t\t++ DoW: Factions MENU ++")
    click.echo("\tType one of the following options:\n")

    click.echo("\tList factions >> factions list-factions")
    click.echo("\tGet faction >> factions get-faction {faction-UUID|name}")
    click.echo()


@factions.command(name="list-factions")
def list_factions() -> None:
    """Display all factions stored in the database."""

    click.echo("\t++ Record of all factions ++\n")

    db = None
    try:
        db = create_database_client()

        with db.session() as session:
            faction_service = FactionService(session)

            # Retrieve factions through the service.
            all_factions = faction_service.list_all()

            # Handle an empty database.
            if not all_factions:
                click.echo("++ No factions found ++")
                return

            # Build the Rich table while the session is open.
            result_table = FactionDisplay.factions_table(all_factions)

        # Display the table after exiting the session.
        console.print(result_table)
        click.echo()

    except SQLAlchemyError as error:
        raise click.ClickException(f"Database operation failed: {error}") from error

    finally:
        if db is not None:
            db.close()


def _find_faction(
    faction_service: FactionService,
    identifier: str,
) -> Faction | None:
    """Look a faction up by UUID, falling back to its name."""

    try:
        faction_uuid = UUID(identifier)
    except ValueError:
        return faction_service.get_by_name(identifier)

    return faction_service.get(faction_uuid)


@factions.command(name="get-faction")
@click.argument("identifier")
def get_faction(identifier: str) -> None:
    """Display a faction using its UUID or name."""

    click.echo("\t++ Retrieving Faction Records ++\n")

    db = None
    try:
        db = create_database_client()

        with db.session() as session:
            faction_service = FactionService(session)

            existing_faction = _find_faction(faction_service, identifier)

            if existing_faction is None:
                raise click.ClickException(f"Faction not found: {identifier}")

            # Build the table while the session is active
            result_table = FactionDisplay.faction_table(
                existing_faction,
                title="Faction Details",
            )

        # Display after successful database operation
        console.print(result_table)

    except SQLAlchemyError as error:
        raise click.ClickException(f"Database operation failed: {error}") from error

    finally:
        if db is not None:
            db.close()
