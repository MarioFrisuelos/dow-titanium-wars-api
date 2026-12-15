import shlex
import click

from src.cli.menu_cli import (
    menu,
    lore,
    display_menu,
    display_exit_message,
)

from src.cli.campaign_cli import campaign

from src.cli.mission_cli import missions

from src.cli.factions_cli import factions

from src.cli.mission_participant_cli import participants

from src.cli.match_record_cli import matches

from src.cli.leaderboard_cli import leaderboard

from src.cli.player_cli import players

@click.group()
def cli() -> None:
    """Main application CLI."""
    pass


# Register all CLI commands
cli.add_command(menu)
cli.add_command(lore)
cli.add_command(campaign)
cli.add_command(missions)
cli.add_command(factions)
cli.add_command(participants)
cli.add_command(matches)
cli.add_command(leaderboard)
cli.add_command(players)


def interactive_cli():
    click.echo("\t\t++ DoW Titanium Wars - Campaign Generator ++\n")
    click.echo("\tIn the grim darkness of the far future, there is only war.\n\n")

    display_menu()

    while True:
        try:
            user_input = click.prompt("++ Choice", prompt_suffix=" >> ")
            click.echo("\n")

            if user_input.strip().lower() in ("exit", "quit"):
                display_exit_message()
                break

            if not user_input.strip():
                continue

            args = shlex.split(user_input)

            cli.main(args=args, standalone_mode=False, prog_name="cli")

        except click.ClickException as error:
            error.show()

        except (EOFError, KeyboardInterrupt):
            click.echo("\nHasta la vista, baby!")
            break

        except ValueError as error:
            click.echo(f"Invalid command: {error}")


if __name__ == "__main__":
    interactive_cli()
