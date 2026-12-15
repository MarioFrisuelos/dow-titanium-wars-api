import click
from rich.console import Console
from sqlalchemy.exc import SQLAlchemyError

from src.cli.display.player_display import PlayerDisplay
from src.db.factory import create_database_client
from src.schemas.player_dto import PlayerDTO
from src.services.player_service import PlayerService

console = Console()

NO_VALUE = "none"


@click.group(invoke_without_command=True)
@click.pass_context
def players(ctx: click.Context) -> None:
    """Manage Dawn of War players."""

    if ctx.invoked_subcommand is not None:
        return

    click.echo("\t\t++ DoW: Players MENU ++")
    click.echo("\tType one of the following options:\n")

    click.echo("\tCreate player >> players cre-player")
    click.echo("\tList players >> players list-players [--active | --inactive]")
    click.echo("\tGet player >> players get-player {player-ID}")
    click.echo("\tUpdate player >> players up-player {player-ID}")
    click.echo("\tRetire player >> players de-player {player-ID}")
    click.echo()


def parse_optional_id(raw: str) -> int | str | None:
    """'none' means no value; digits become an int; anything else is
    passed through so the DTO rejects it with the standard message."""

    raw = raw.strip()

    if raw.lower() == NO_VALUE:
        return None

    if raw.isdigit():
        return int(raw)

    return raw


def prompt_player_data(current: dict | None = None) -> PlayerDTO:
    """Prompt for player data and validate it.

    When current is supplied, its values are used as defaults and the
    active flag is asked too. New players are always active.
    """

    current = current or {}

    nickname = click.prompt(
        "Nickname",
        default=current.get("nickname"),
        show_default=bool(current),
        prompt_suffix=" >> ",
    )

    current_email = current.get("email")

    email = click.prompt(
        f"Email ('{NO_VALUE}' for no email)",
        default=current_email if current_email is not None else NO_VALUE,
        prompt_suffix=" >> ",
    ).strip()

    if email.lower() == NO_VALUE:
        email = None

    current_faction = current.get("preferred_faction_id")

    faction_input = click.prompt(
        f"Preferred faction ID ('{NO_VALUE}' for no faction)",
        default=str(current_faction) if current_faction is not None else NO_VALUE,
        prompt_suffix=" >> ",
    )

    values = {
        "nickname": nickname,
        "email": email,
        "preferred_faction_id": parse_optional_id(faction_input),
    }

    if current:
        values["is_active"] = click.confirm(
            "Active",
            default=current.get("is_active", True),
        )

    try:
        return PlayerDTO.from_dict(values)
    except ValueError as error:
        raise click.ClickException(str(error)) from error


@players.command(name="cre-player")
def create_player() -> None:
    """Create a new player."""

    click.echo("\t++ A new commander enters the war! ++\n")

    player_dto = prompt_player_data()

    db = None

    try:
        db = create_database_client()

        with db.session() as session:
            player_service = PlayerService(session)

            new_player = player_service.create(player_dto)

            result_table = PlayerDisplay.player_table(
                new_player,
                title="New Player",
            )

        console.print("\n[bold green]Player created successfully![/bold green]\n")
        console.print(result_table)

    except ValueError as error:
        raise click.ClickException(str(error)) from error

    except SQLAlchemyError as error:
        raise click.ClickException(f"Database operation failed: {error}") from error

    finally:
        if db is not None:
            db.close()


@players.command(name="get-player")
@click.argument("player_id", type=click.IntRange(min=1))
def get_player(player_id: int) -> None:
    """Retrieve a player by its integer ID."""

    click.echo("\t++ Retrieving Player Records ++\n")

    db = None

    try:
        db = create_database_client()

        with db.session() as session:
            player_service = PlayerService(session)

            existing_player = player_service.get(player_id)

            if existing_player is None:
                raise click.ClickException(
                    f"Player with ID {player_id} does not exist."
                )

            result_table = PlayerDisplay.player_table(
                existing_player,
                title="Player Details",
            )

        console.print(result_table)

    except SQLAlchemyError as error:
        raise click.ClickException(f"Database operation failed: {error}") from error

    finally:
        if db is not None:
            db.close()


@players.command(name="list-players")
@click.option(
    "--active/--inactive",
    "is_active",
    default=None,
    help="Show only active or only retired players. Default: all.",
)
def list_players(is_active: bool | None) -> None:
    """Display all players."""

    click.echo("\t++ Record of all players ++\n")

    db = None

    try:
        db = create_database_client()

        with db.session() as session:
            player_service = PlayerService(session)

            player_list = player_service.list_all(is_active=is_active)

            if not player_list:
                click.echo("No players found.")
                return

            result_table = PlayerDisplay.players_table(player_list)

        console.print(result_table)

    except SQLAlchemyError as error:
        raise click.ClickException(f"Database operation failed: {error}") from error

    finally:
        if db is not None:
            db.close()


@players.command(name="up-player")
@click.argument("player_id", type=click.IntRange(min=1))
def update_player(player_id: int) -> None:
    """Replace the nickname, email, preferred faction and active flag."""

    click.echo("\t++ Update Player Records ++\n")

    db = None

    try:
        db = create_database_client()

        # Fetch current player details.
        with db.session() as session:
            player_service = PlayerService(session)

            existing_player = player_service.get(player_id)

            if existing_player is None:
                raise click.ClickException(
                    f"Player with ID {player_id} does not exist."
                )

            current = {
                "nickname": existing_player.nickname,
                "email": existing_player.email,
                "preferred_faction_id": existing_player.preferred_faction_id,
                "is_active": existing_player.is_active,
            }

        console.print("[cyan]Player found. Enter updated values.[/cyan]")
        console.print("Press Enter to keep the existing value.\n")

        player_dto = prompt_player_data(current=current)

        # Perform the update in a new transaction.
        with db.session() as session:
            player_service = PlayerService(session)

            updated_player = player_service.update(player_id, player_dto)

            if updated_player is None:
                raise click.ClickException(f"Player no longer exists: {player_id}")

            result_table = PlayerDisplay.player_table(
                updated_player,
                title="Updated Player",
            )

        console.print("\n[bold green]Player updated successfully![/bold green]\n")
        console.print(result_table)

    except ValueError as error:
        raise click.ClickException(str(error)) from error

    except SQLAlchemyError as error:
        raise click.ClickException(f"Database operation failed: {error}") from error

    finally:
        if db is not None:
            db.close()


@players.command(name="de-player")
@click.argument("player_id", type=click.IntRange(min=1))
def delete_player(player_id: int) -> None:
    """Retire a player by its integer ID. The player's history is kept."""

    click.echo("\t++ Player Retirement Records ++\n")

    db = None

    try:
        db = create_database_client()

        # Retrieve and display the player first.
        with db.session() as session:
            player_service = PlayerService(session)

            existing_player = player_service.get(player_id)

            if existing_player is None:
                raise click.ClickException(
                    f"Player with ID {player_id} does not exist."
                )

            nickname = existing_player.nickname

            result_table = PlayerDisplay.player_table(
                existing_player,
                title="Player to Retire",
            )

        console.print(result_table)

        console.print(
            "\n[bold yellow]Note:[/bold yellow] "
            "The player is marked as not active. "
            "Missions and match records keep their link to the player.\n"
        )

        confirmed = click.confirm(
            f"Retire player '{nickname}'?",
            default=False,
        )

        if not confirmed:
            click.echo("\nPlayer retirement cancelled.")
            return

        # Retire in a separate transaction.
        with db.session() as session:
            player_service = PlayerService(session)

            deleted = player_service.delete(player_id)

            if not deleted:
                raise click.ClickException(f"Player no longer exists: {player_id}")

        console.print("\n[bold green]Player retired successfully![/bold green]")
        console.print(f"Retired: {nickname}")

    except SQLAlchemyError as error:
        raise click.ClickException(f"Database operation failed: {error}") from error

    finally:
        if db is not None:
            db.close()
