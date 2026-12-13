from typing import Any

from fastapi import APIRouter, Body, HTTPException, Query, status

from src.api.dependencies import database_session
from src.api.serializers.mission_participant_serializer import (
    mission_participant_to_dict,
)
from src.schemas.mission_participant_dto import MissionParticipantDTO
from src.services.mission_participant_service import MissionParticipantService

router = APIRouter(
    prefix="/mission-participants",
    tags=["Mission Participants"],
)


def __validate_mission_participant_data(
    payload: dict[str, Any],
) -> MissionParticipantDTO:
    """Convert a JSON request body into a validated MissionParticipantDTO."""

    try:
        return MissionParticipantDTO.from_dict(payload)

    except (ValueError, TypeError) as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(error),
        ) from error


def __unprocessable(error: ValueError) -> HTTPException:
    """Turn a service validation error, such as a missing mission, into a 422."""

    return HTTPException(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        detail=str(error),
    )


def __not_found() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Mission participant not found.",
    )


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
)
def create_mission_participant(
    payload: dict[str, Any] = Body(...),
) -> dict[str, Any]:
    """Add a faction to an existing mission."""

    mission_participant_dto = __validate_mission_participant_data(payload)

    with database_session() as session:
        mission_participant_service = MissionParticipantService(session)

        try:
            new_mission_participant = mission_participant_service.create(
                mission_participant_dto
            )
        except ValueError as error:
            raise __unprocessable(error) from error

        result = mission_participant_to_dict(new_mission_participant)

    return result


@router.get("")
def list_mission_participants(
    mission_id: int = Query(..., ge=1),
) -> list[dict[str, Any]]:
    """Return all participants of a mission."""

    with database_session() as session:
        mission_participant_service = MissionParticipantService(session)

        try:
            participants = mission_participant_service.list_by_mission(mission_id)
        except ValueError as error:
            raise __unprocessable(error) from error

        result = [
            mission_participant_to_dict(participant) for participant in participants
        ]

    return result


@router.get("/{mission_participant_id}")
def get_mission_participant(
    mission_participant_id: int,
) -> dict[str, Any]:
    """Retrieve a mission participant by ID."""

    with database_session() as session:
        mission_participant_service = MissionParticipantService(session)

        mission_participant = mission_participant_service.get(mission_participant_id)

        if mission_participant is None:
            raise __not_found()

        result = mission_participant_to_dict(mission_participant)

    return result


@router.put("/{mission_participant_id}")
def update_mission_participant(
    mission_participant_id: int,
    payload: dict[str, Any] = Body(...),
) -> dict[str, Any]:
    """Replace all fields of a mission participant."""

    mission_participant_dto = __validate_mission_participant_data(payload)

    with database_session() as session:
        mission_participant_service = MissionParticipantService(session)

        try:
            updated_mission_participant = mission_participant_service.update(
                mission_participant_id,
                mission_participant_dto,
            )
        except ValueError as error:
            raise __unprocessable(error) from error

        if updated_mission_participant is None:
            raise __not_found()

        result = mission_participant_to_dict(updated_mission_participant)

    return result


@router.delete("/{mission_participant_id}")
def delete_mission_participant(
    mission_participant_id: int,
) -> dict[str, Any]:
    """Delete a mission participant and its match record."""

    with database_session() as session:
        mission_participant_service = MissionParticipantService(session)

        deleted = mission_participant_service.delete(mission_participant_id)

        if not deleted:
            raise __not_found()

    return {
        "deleted": True,
        "id": mission_participant_id,
    }
