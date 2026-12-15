import click
from rich.console import Console
from sqlalchemy.exc import SQLAlchemyError

from src.cli.display.mission_participant_display import MissionParticipantDisplay
from src.db.factory import create_database_client
from src.repositories.mission_repository import MissionRepository
from src.schemas.mission_participant_dto import MissionParticipantDTO
from src.services.mission_participant_service import MissionParticipantService

console = Console()

NO_TEAM = "none"
NO_PLAYER = "none"


@click.group(invoke_without_command=True)
@click.pass_context
def participants(ctx: click.Context) -> None:
    """Manage Dawn of War mission participants."""

    if ctx.invoked_subcommand is not None:
        return

    click.echo("\t\t++ DoW: Mission Participants MENU ++")
    click.echo("\tType one of the following options:\n")

    click.echo("\tCreate participant >> participants cre-participant")
    click.echo("\tList participants >> participants list-participants {mission-ID}")
    click.echo("\tGet participant >> participants get-participant {participant-ID}")
    click.echo("\tUpdate participant >> participants up-participant {participant-ID}")
    click.echo("\tDelete participant >> participants de-participant {participant-ID}")
    click.echo()


def prompt_participant_data(
    mission_id: int | None = None,
    current: dict | None = None,
) -> MissionParticipantDTO:
    """Prompt for participant data and validate it.

    When mission_id is supplied, it is not prompted for.
    When current is supplied, its values are used as defaults.
    """

    current = current or {}

    if mission_id is None:
        mission_id = click.prompt(
            "Mission ID",
            type=click.IntRange(min=1),
            default=current.get("mission_id"),
            show_default=bool(current),
            prompt_suffix=" >> ",
        )

    faction_id = click.prompt(
        "Faction ID",
        type=click.IntRange(min=1),
        default=current.get("faction_id"),
        show_default=bool(current),
        prompt_suffix=" >> ",
    )

    current_team = current.get("team_number")

    team_input = click.prompt(
        f"Team number ('{NO_TEAM}' for no team)",
        default=str(current_team) if current_team is not None else NO_TEAM,
        prompt_suffix=" >> ",
    ).strip()

    if team_input.lower() == NO_TEAM:
        team_number = None
    elif team_input.isdigit():
        team_number = int(team_input)
    else:
        # Let the DTO reject it with the standard message.
        team_number = team_input

    current_player = current.get("player_id")

    player_input = click.prompt(
        f"Player ID ('{NO_PLAYER}' for no player)",
        default=str(current_player) if current_player is not None else NO_PLAYER,
        prompt_suffix=" >> ",
    ).strip()

    if player_input.lower() == NO_PLAYER:
        player_id = None
    elif player_input.isdigit():
        player_id = int(player_input)
    else:
        # Let the DTO reject it with the standard message.
        player_id = player_input

    try:
        return MissionParticipantDTO.from_dict(
            {
                "mission_id": mission_id,
                "faction_id": faction_id,
                "team_number": team_number,
                "player_id": player_id,
            }
        )
    except ValueError as error:
        raise click.ClickException(str(error)) from error


@participants.command(name="cre-participant")
def create_participant() -> None:
    """Add a faction to an existing mission."""

    click.echo("\t++ A new faction joins the battle! ++\n")

    db = None

    try:
        db = create_database_client()

        mission_id = click.prompt(
            "Mission ID",
            type=click.IntRange(min=1),
            prompt_suffix=" >> ",
        )

        # Verify the parent mission before requesting participant details.
        with db.session() as session:
            existing_mission = MissionRepository(session).get_by_id(mission_id)

            if existing_mission is None:
                raise click.ClickException(
                    f"Mission with ID {mission_id} does not exist."
                )

            mission_name = existing_mission.name

        console.print(f"\n[green]Mission found:[/green] {mission_name}\n")

        participant_dto = prompt_participant_data(mission_id=mission_id)

        with db.session() as session:
            participant_service = MissionParticipantService(session)

            new_participant = participant_service.create(participant_dto)

            result_table = MissionParticipantDisplay.participant_table(
                new_participant,
                title="New Participant",
            )

        console.print("\n[bold green]Participant created successfully![/bold green]\n")
        console.print(result_table)

    except ValueError as error:
        raise click.ClickException(str(error)) from error

    except SQLAlchemyError as error:
        raise click.ClickException(f"Database operation failed: {error}") from error

    finally:
        if db is not None:
            db.close()


@participants.command(name="get-participant")
@click.argument("participant_id", type=click.IntRange(min=1))
def get_participant(participant_id: int) -> None:
    """Retrieve a mission participant by its integer ID."""

    click.echo("\t++ Retrieving Participant Records ++\n")

    db = None

    try:
        db = create_database_client()

        with db.session() as session:
            participant_service = MissionParticipantService(session)

            existing_participant = participant_service.get(participant_id)

            if existing_participant is None:
                raise click.ClickException(
                    f"Participant with ID {participant_id} does not exist."
                )

            result_table = MissionParticipantDisplay.participant_table(
                existing_participant,
                title="Participant Details",
            )

        console.print(result_table)

    except SQLAlchemyError as error:
        raise click.ClickException(f"Database operation failed: {error}") from error

    finally:
        if db is not None:
            db.close()


@participants.command(name="list-participants")
@click.argument("mission_id", type=click.IntRange(min=1))
def list_participants(mission_id: int) -> None:
    """Display all participants of a mission."""

    click.echo("\t++ Record of all mission participants ++\n")

    db = None

    try:
        db = create_database_client()

        with db.session() as session:
            participant_service = MissionParticipantService(session)

            participant_list = participant_service.list_by_mission(mission_id)

            if not participant_list:
                click.echo("No participants found.")
                return

            result_table = MissionParticipantDisplay.participants_table(
                participant_list
            )

        console.print(result_table)

    except ValueError as error:
        raise click.ClickException(str(error)) from error

    except SQLAlchemyError as error:
        raise click.ClickException(f"Database operation failed: {error}") from error

    finally:
        if db is not None:
            db.close()


@participants.command(name="up-participant")
@click.argument("participant_id", type=click.IntRange(min=1))
def update_participant(participant_id: int) -> None:
    """Replace the mission, faction, team and player of a participant."""

    click.echo("\t++ Update Participant Records ++\n")

    db = None

    try:
        db = create_database_client()

        # Fetch current participant details.
        with db.session() as session:
            participant_service = MissionParticipantService(session)

            existing_participant = participant_service.get(participant_id)

            if existing_participant is None:
                raise click.ClickException(
                    f"Participant with ID {participant_id} does not exist."
                )

            current = {
                "mission_id": existing_participant.mission_id,
                "faction_id": existing_participant.faction_id,
                "team_number": existing_participant.team_number,
                "player_id": existing_participant.player_id,
            }

        console.print("[cyan]Participant found. Enter updated values.[/cyan]")
        console.print("Press Enter to keep the existing value.\n")

        participant_dto = prompt_participant_data(current=current)

        # Perform the update in a new transaction.
        with db.session() as session:
            participant_service = MissionParticipantService(session)

            updated_participant = participant_service.update(
                participant_id,
                participant_dto,
            )

            if updated_participant is None:
                raise click.ClickException(
                    f"Participant no longer exists: {participant_id}"
                )

            result_table = MissionParticipantDisplay.participant_table(
                updated_participant,
                title="Updated Participant",
            )

        console.print("\n[bold green]Participant updated successfully![/bold green]\n")
        console.print(result_table)

    except ValueError as error:
        raise click.ClickException(str(error)) from error

    except SQLAlchemyError as error:
        raise click.ClickException(f"Database operation failed: {error}") from error

    finally:
        if db is not None:
            db.close()


@participants.command(name="de-participant")
@click.argument("participant_id", type=click.IntRange(min=1))
def delete_participant(participant_id: int) -> None:
    """Delete a mission participant by its integer ID."""

    click.echo("\t++ Participant Deletion Records ++\n")

    db = None

    try:
        db = create_database_client()

        # Retrieve and display the participant first.
        with db.session() as session:
            participant_service = MissionParticipantService(session)

            existing_participant = participant_service.get(participant_id)

            if existing_participant is None:
                raise click.ClickException(
                    f"Participant with ID {participant_id} does not exist."
                )

            faction_name = existing_participant.faction.name

            result_table = MissionParticipantDisplay.participant_table(
                existing_participant,
                title="Participant to Delete",
            )

        console.print(result_table)

        console.print(
            "\n[bold red]Warning:[/bold red] "
            "Deleting this participant also deletes its match record.\n"
        )

        confirmed = click.confirm(
            f"Remove '{faction_name}' from mission?",
            default=False,
        )

        if not confirmed:
            click.echo("\nParticipant deletion cancelled.")
            return

        # Delete in a separate transaction.
        with db.session() as session:
            participant_service = MissionParticipantService(session)

            deleted = participant_service.delete(participant_id)

            if not deleted:
                raise click.ClickException(
                    f"Participant no longer exists: {participant_id}"
                )

        console.print("\n[bold green]Participant deleted successfully![/bold green]")
        console.print(f"Deleted: {faction_name}")

    except SQLAlchemyError as error:
        raise click.ClickException(f"Database operation failed: {error}") from error

    finally:
        if db is not None:
            db.close()
