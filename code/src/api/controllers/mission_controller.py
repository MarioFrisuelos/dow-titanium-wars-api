from typing import Any

from fastapi import APIRouter, Body, HTTPException, status

from src.api.dependencies import database_session
from src.api.serializers.mission_serializer import mission_to_dict
from src.schemas.mission_dto import MissionDTO
from src.services.mission_service import MissionService

router = APIRouter(
    prefix="/missions",
    tags=["Missions"],
)


def __validate_mission_data(
    payload: dict[str, Any],
) -> MissionDTO:
    """Convert a JSON request body into a validated MissionDTO."""

    try:
        return MissionDTO.from_dict(payload)

    except (ValueError, TypeError) as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(error),
        ) from error


def __unprocessable(error: ValueError) -> HTTPException:
    """Turn a service validation error, such as a missing campaign, into a 422."""

    return HTTPException(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        detail=str(error),
    )


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
)
def create_mission(
    payload: dict[str, Any] = Body(...),
) -> dict[str, Any]:
    """Create a new mission in an existing campaign."""

    mission_dto = __validate_mission_data(payload)

    with database_session() as session:
        mission_service = MissionService(session)

        try:
            new_mission = mission_service.create(mission_dto)
        except ValueError as error:
            raise __unprocessable(error) from error

        result = mission_to_dict(new_mission)

    return result


@router.get("")
def list_missions() -> list[dict[str, Any]]:
    """Return all missions."""

    with database_session() as session:
        mission_service = MissionService(session)

        missions = mission_service.list_all()

        result = [mission_to_dict(mission) for mission in missions]

    return result


@router.get("/{mission_id}")
def get_mission(
    mission_id: int,
) -> dict[str, Any]:
    """Retrieve a mission by ID."""

    with database_session() as session:
        mission_service = MissionService(session)

        mission = mission_service.get_by_id(mission_id)

        if mission is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Mission not found.",
            )

        result = mission_to_dict(mission)

    return result


@router.put("/{mission_id}")
def update_mission(
    mission_id: int,
    payload: dict[str, Any] = Body(...),
) -> dict[str, Any]:
    """Replace editable mission fields."""

    mission_dto = __validate_mission_data(payload)

    with database_session() as session:
        mission_service = MissionService(session)

        try:
            updated_mission = mission_service.update(
                mission_id,
                mission_dto,
            )
        except ValueError as error:
            raise __unprocessable(error) from error

        if updated_mission is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Mission not found.",
            )

        result = mission_to_dict(updated_mission)

    return result


@router.delete("/{mission_id}")
def delete_mission(
    mission_id: int,
) -> dict[str, Any]:
    """Delete an existing mission and its participants."""

    with database_session() as session:
        mission_service = MissionService(session)

        deleted = mission_service.delete(mission_id)

        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Mission not found.",
            )

    return {
        "deleted": True,
        "id": mission_id,
    }
