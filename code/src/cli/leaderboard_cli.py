import click
from rich.console import Console
from sqlalchemy.exc import SQLAlchemyError

from src.cli.display.leaderboard_display import LeaderboardDisplay
from src.db.factory import create_database_client
from src.services.leaderboard_service import LeaderboardService

console = Console()


@click.group(invoke_without_command=True)
@click.pass_context
def leaderboard(ctx: click.Context) -> None:
    """Display the Dawn of War faction leaderboard."""

    if ctx.invoked_subcommand is not None:
        return

    click.echo("\t\t++ DoW: Leaderboard MENU ++")
    click.echo("\tType one of the following options:\n")

    click.echo("\tList leaderboard >> leaderboard list-leaderboard")
    click.echo()


@leaderboard.command(name="list-leaderboard")
def list_leaderboard() -> None:
    """Display all factions in ranking order."""

    click.echo("\t++ Ranking of all factions ++\n")

    db = None

    try:
        db = create_database_client()

        with db.session() as session:
            leaderboard_service = LeaderboardService(session)

            ranking = leaderboard_service.list_ranking()

            if not ranking:
                click.echo("No leaderboard entries found.")
                return

            result_table = LeaderboardDisplay.leaderboard_table(ranking)

        console.print(result_table)

    except SQLAlchemyError as error:
        raise click.ClickException(f"Database operation failed: {error}") from error

    finally:
        if db is not None:
            db.close()
