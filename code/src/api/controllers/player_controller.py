from typing import Any

from fastapi import APIRouter, Body, HTTPException, Query, status

from src.api.dependencies import database_session
from src.api.serializers.player_serializer import player_to_dict
from src.schemas.player_dto import PlayerDTO
from src.services.player_service import PlayerService

router = APIRouter(
    prefix="/players",
    tags=["Players"],
)


def __validate_player_data(
    payload: dict[str, Any],
) -> PlayerDTO:
    """Convert a JSON request body into a validated PlayerDTO."""

    try:
        return PlayerDTO.from_dict(payload)

    except (ValueError, TypeError) as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(error),
        ) from error


def __unprocessable(error: ValueError) -> HTTPException:
    """Turn a service validation error, such as a taken nickname, into a 422."""

    return HTTPException(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        detail=str(error),
    )


def __not_found() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Player not found.",
    )


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
)
def create_player(
    payload: dict[str, Any] = Body(...),
) -> dict[str, Any]:
    """Create a new player."""

    player_dto = __validate_player_data(payload)

    with database_session() as session:
        player_service = PlayerService(session)

        try:
            new_player = player_service.create(player_dto)
        except ValueError as error:
            raise __unprocessable(error) from error

        result = player_to_dict(new_player)

    return result


@router.get("")
def list_players(
    is_active: bool | None = Query(None),
    limit: int | None = Query(None, ge=1),
    offset: int = Query(0, ge=0),
) -> list[dict[str, Any]]:
    """Return players by ID. Without limit, every row is returned."""

    with database_session() as session:
        player_service = PlayerService(session)

        players = player_service.list_all(
            is_active=is_active,
            limit=limit,
            offset=offset,
        )

        result = [player_to_dict(player) for player in players]

    return result


@router.get("/{player_id}")
def get_player(
    player_id: int,
) -> dict[str, Any]:
    """Retrieve a player by ID."""

    with database_session() as session:
        player_service = PlayerService(session)

        player = player_service.get(player_id)

        if player is None:
            raise __not_found()

        result = player_to_dict(player)

    return result


@router.put("/{player_id}")
def update_player(
    player_id: int,
    payload: dict[str, Any] = Body(...),
) -> dict[str, Any]:
    """Replace all editable fields of a player. id, uuid and created_at are kept."""

    player_dto = __validate_player_data(payload)

    with database_session() as session:
        player_service = PlayerService(session)

        try:
            updated_player = player_service.update(player_id, player_dto)
        except ValueError as error:
            raise __unprocessable(error) from error

        if updated_player is None:
            raise __not_found()

        result = player_to_dict(updated_player)

    return result


@router.delete("/{player_id}")
def delete_player(
    player_id: int,
) -> dict[str, Any]:
    """Retire a player (is_active false). The row and its history are kept."""

    with database_session() as session:
        player_service = PlayerService(session)

        deleted = player_service.delete(player_id)

        if not deleted:
            raise __not_found()

    return {
        "deleted": True,
        "id": player_id,
    }
