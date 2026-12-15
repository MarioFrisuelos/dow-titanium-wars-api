import click
from rich.console import Console
from sqlalchemy.exc import SQLAlchemyError

from src.cli.display.match_record_display import MatchRecordDisplay
from src.db.factory import create_database_client
from src.repositories.mission_participant_repository import (
    MissionParticipantRepository,
)
from src.schemas.match_record_dto import RESULT_VALUES, MatchRecordDTO
from src.services.match_record_service import MatchRecordService

console = Console()


@click.group(invoke_without_command=True)
@click.pass_context
def matches(ctx: click.Context) -> None:
    """Manage Dawn of War match records."""

    if ctx.invoked_subcommand is not None:
        return

    click.echo("\t\t++ DoW: Match Records MENU ++")
    click.echo("\tType one of the following options:\n")

    click.echo("\tCreate match record >> matches cre-match")
    click.echo("\tList match records >> matches list-matches {mission-ID}")
    click.echo("\tGet match record >> matches get-match {match-ID}")
    click.echo("\tUpdate match record >> matches up-match {match-ID}")
    click.echo("\tDelete match record >> matches de-match {match-ID}")
    click.echo()


def prompt_match_record_data(
    participant_id: int | None = None,
    current: dict | None = None,
) -> MatchRecordDTO:
    """Prompt for match record data and validate it.

    When participant_id is supplied, it is not prompted for.
    When current is supplied, its values are used as defaults.
    The recorded time is not prompted for: the service sets it on
    create and keeps it on update.
    The player is not prompted for either: the service takes the
    participant's player.
    """

    current = current or {}

    if participant_id is None:
        participant_id = click.prompt(
            "Participant ID",
            type=click.IntRange(min=1),
            default=current.get("participant_id"),
            show_default=bool(current),
            prompt_suffix=" >> ",
        )

    # Free text, so the DTO rejects bad values with the standard message.
    result = click.prompt(
        f"Result ({RESULT_VALUES})",
        default=current.get("result"),
        show_default=bool(current),
        prompt_suffix=" >> ",
    ).strip().lower()

    try:
        return MatchRecordDTO.from_dict(
            {
                "participant_id": participant_id,
                "result": result,
            }
        )
    except ValueError as error:
        raise click.ClickException(str(error)) from error


@matches.command(name="cre-match")
def create_match() -> None:
    """Record the result of an existing mission participant."""

    click.echo("\t++ The battle is decided! ++\n")

    db = None

    try:
        db = create_database_client()

        participant_id = click.prompt(
            "Participant ID",
            type=click.IntRange(min=1),
            prompt_suffix=" >> ",
        )

        # Verify the participant before requesting the result.
        with db.session() as session:
            existing_participant = MissionParticipantRepository(session).get_by_id(
                participant_id
            )

            if existing_participant is None:
                raise click.ClickException(
                    f"Participant with ID {participant_id} does not exist."
                )

            participant_label = (
                f"{existing_participant.faction.name} "
                f"in {existing_participant.mission.name}"
            )

            if existing_participant.player is not None:
                participant_label += (
                    f", played by {existing_participant.player.nickname}"
                )

        console.print(f"\n[green]Participant found:[/green] {participant_label}\n")

        match_record_dto = prompt_match_record_data(participant_id=participant_id)

        with db.session() as session:
            match_record_service = MatchRecordService(session)

            new_match_record = match_record_service.create(match_record_dto)

            result_table = MatchRecordDisplay.match_record_table(
                new_match_record,
                title="New Match Record",
            )

        console.print("\n[bold green]Match record created successfully![/bold green]\n")
        console.print(result_table)

    except ValueError as error:
        raise click.ClickException(str(error)) from error

    except SQLAlchemyError as error:
        raise click.ClickException(f"Database operation failed: {error}") from error

    finally:
        if db is not None:
            db.close()


@matches.command(name="get-match")
@click.argument("match_record_id", type=click.IntRange(min=1))
def get_match(match_record_id: int) -> None:
    """Retrieve a match record by its integer ID."""

    click.echo("\t++ Retrieving Match Records ++\n")

    db = None

    try:
        db = create_database_client()

        with db.session() as session:
            match_record_service = MatchRecordService(session)

            existing_match_record = match_record_service.get(match_record_id)

            if existing_match_record is None:
                raise click.ClickException(
                    f"Match record with ID {match_record_id} does not exist."
                )

            result_table = MatchRecordDisplay.match_record_table(
                existing_match_record,
                title="Match Record Details",
            )

        console.print(result_table)

    except SQLAlchemyError as error:
        raise click.ClickException(f"Database operation failed: {error}") from error

    finally:
        if db is not None:
            db.close()


@matches.command(name="list-matches")
@click.argument("mission_id", type=click.IntRange(min=1))
def list_matches(mission_id: int) -> None:
    """Display all match records of a mission."""

    click.echo("\t++ Record of all mission results ++\n")

    db = None

    try:
        db = create_database_client()

        with db.session() as session:
            match_record_service = MatchRecordService(session)

            match_record_list = match_record_service.list_by_mission(mission_id)

            if not match_record_list:
                click.echo("No match records found.")
                return

            result_table = MatchRecordDisplay.match_records_table(match_record_list)

        console.print(result_table)

    except ValueError as error:
        raise click.ClickException(str(error)) from error

    except SQLAlchemyError as error:
        raise click.ClickException(f"Database operation failed: {error}") from error

    finally:
        if db is not None:
            db.close()


@matches.command(name="up-match")
@click.argument("match_record_id", type=click.IntRange(min=1))
def update_match(match_record_id: int) -> None:
    """Replace the participant and result of a match record."""

    click.echo("\t++ Update Match Records ++\n")

    db = None

    try:
        db = create_database_client()

        # Fetch current match record details.
        with db.session() as session:
            match_record_service = MatchRecordService(session)

            existing_match_record = match_record_service.get(match_record_id)

            if existing_match_record is None:
                raise click.ClickException(
                    f"Match record with ID {match_record_id} does not exist."
                )

            current = {
                "participant_id": existing_match_record.participant_id,
                "result": existing_match_record.result.value,
            }

        console.print("[cyan]Match record found. Enter updated values.[/cyan]")
        console.print("Press Enter to keep the existing value.\n")

        match_record_dto = prompt_match_record_data(current=current)

        # Perform the update in a new transaction.
        with db.session() as session:
            match_record_service = MatchRecordService(session)

            updated_match_record = match_record_service.update(
                match_record_id,
                match_record_dto,
            )

            if updated_match_record is None:
                raise click.ClickException(
                    f"Match record no longer exists: {match_record_id}"
                )

            result_table = MatchRecordDisplay.match_record_table(
                updated_match_record,
                title="Updated Match Record",
            )

        console.print("\n[bold green]Match record updated successfully![/bold green]\n")
        console.print(result_table)

    except ValueError as error:
        raise click.ClickException(str(error)) from error

    except SQLAlchemyError as error:
        raise click.ClickException(f"Database operation failed: {error}") from error

    finally:
        if db is not None:
            db.close()


@matches.command(name="de-match")
@click.argument("match_record_id", type=click.IntRange(min=1))
def delete_match(match_record_id: int) -> None:
    """Delete a match record by its integer ID."""

    click.echo("\t++ Match Record Deletion Records ++\n")

    db = None

    try:
        db = create_database_client()

        # Retrieve and display the match record first.
        with db.session() as session:
            match_record_service = MatchRecordService(session)

            existing_match_record = match_record_service.get(match_record_id)

            if existing_match_record is None:
                raise click.ClickException(
                    f"Match record with ID {match_record_id} does not exist."
                )

            faction_name = existing_match_record.participant.faction.name

            result_table = MatchRecordDisplay.match_record_table(
                existing_match_record,
                title="Match Record to Delete",
            )

        console.print(result_table)

        confirmed = click.confirm(
            f"Delete the match record of '{faction_name}'?",
            default=False,
        )

        if not confirmed:
            click.echo("\nMatch record deletion cancelled.")
            return

        # Delete in a separate transaction.
        with db.session() as session:
            match_record_service = MatchRecordService(session)

            deleted = match_record_service.delete(match_record_id)

            if not deleted:
                raise click.ClickException(
                    f"Match record no longer exists: {match_record_id}"
                )

        console.print("\n[bold green]Match record deleted successfully![/bold green]")
        console.print(f"Deleted: match record of {faction_name}")

    except SQLAlchemyError as error:
        raise click.ClickException(f"Database operation failed: {error}") from error

    finally:
        if db is not None:
            db.close()
