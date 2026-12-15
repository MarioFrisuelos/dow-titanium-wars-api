import click
import random


def display_menu() -> None:
    click.echo("\t\t++ DoW MENU ++")
    click.echo("\tType one of the following options:\n")
    click.echo("\tTo know more of the DoW Lore >> lore")
    click.echo("\tTo display campaign options >> campaign")
    click.echo("\tTo display missions options >> missions")
    click.echo("\tTo display factions options >> factions")
    click.echo("\tTo display mission participants options >> participants")
    click.echo("\tTo display match records options >> matches")
    click.echo("\tTo display leaderboard options >> leaderboard")
    click.echo("\tTo display players options >> players")


    click.echo("\n")
    click.echo("\tDisplay menu again >> menu show")
    click.echo("\tTo exit the app >> exit")
    click.echo("\n\n")


def display_lore() -> None:
    click.echo("""
        Set in the grim, dystopian future of the 41st Millennium,
        the series depicts a galaxy locked in unending, total war.

        Humanity's vast galactic empire, the Imperium of Man,
        fights a desperate battle for survival against alien (Xenos)
        species and the corrupting demonic forces of Chaos.
        """)


def display_exit_message() -> None:
    list_messages: list[str] = [
        "++ It is better to die for the Emperor than to live for yourself. ++",
        "++ A suspicious mind is a healthy mind. ++",
        "++ Heresy grows from idleness. ++",
        "++ Ruthlessness is the kindness of the wise. ++",
        "++ Cowards die in shame. ++",
    ]
    click.echo("\n")
    click.echo(f"\t\t {random.choice(list_messages)}\n\n")


@click.group()
def menu() -> None:
    display_menu()


@menu.command()
def lore() -> None:
    """Display Dawn of War lore."""
    display_lore()


@menu.command(name="show")
def show_menu() -> None:
    """Display the main menu."""
    display_menu()
