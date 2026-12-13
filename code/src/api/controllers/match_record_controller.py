from typing import Any

from fastapi import APIRouter, Body, HTTPException, Query, status

from src.api.dependencies import database_session
from src.api.serializers.match_record_serializer import match_record_to_dict
from src.schemas.match_record_dto import MatchRecordDTO
from src.services.match_record_service import MatchRecordService

router = APIRouter(
    prefix="/match-records",
    tags=["Match Records"],
)


def __validate_match_record_data(
    payload: dict[str, Any],
) -> MatchRecordDTO:
    """Convert a JSON request body into a validated MatchRecordDTO."""

    try:
        return MatchRecordDTO.from_dict(payload)

    except (ValueError, TypeError) as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(error),
        ) from error


def __unprocessable(error: ValueError) -> HTTPException:
    """Turn a service validation error, such as a missing participant, into a 422."""

    return HTTPException(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        detail=str(error),
    )


def __not_found() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Match record not found.",
    )


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
)
def create_match_record(
    payload: dict[str, Any] = Body(...),
) -> dict[str, Any]:
    """Record the result of an existing mission participant."""

    match_record_dto = __validate_match_record_data(payload)

    with database_session() as session:
        match_record_service = MatchRecordService(session)

        try:
            new_match_record = match_record_service.create(match_record_dto)
        except ValueError as error:
            raise __unprocessable(error) from error

        result = match_record_to_dict(new_match_record)

    return result


@router.get("")
def list_match_records(
    mission_id: int | None = Query(None, ge=1),
    participant_id: int | None = Query(None, ge=1),
) -> list[dict[str, Any]]:
    """Return the match records of a mission or of a participant."""

    if (mission_id is None) == (participant_id is None):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Provide either mission_id or participant_id.",
        )

    with database_session() as session:
        match_record_service = MatchRecordService(session)

        try:
            if mission_id is not None:
                match_records = match_record_service.list_by_mission(mission_id)
            else:
                match_records = match_record_service.list_by_participant(
                    participant_id
                )
        except ValueError as error:
            raise __unprocessable(error) from error

        result = [match_record_to_dict(record) for record in match_records]

    return result


@router.get("/{match_record_id}")
def get_match_record(
    match_record_id: int,
) -> dict[str, Any]:
    """Retrieve a match record by ID."""

    with database_session() as session:
        match_record_service = MatchRecordService(session)

        match_record = match_record_service.get(match_record_id)

        if match_record is None:
            raise __not_found()

        result = match_record_to_dict(match_record)

    return result


@router.put("/{match_record_id}")
def update_match_record(
    match_record_id: int,
    payload: dict[str, Any] = Body(...),
) -> dict[str, Any]:
    """Replace all fields of a match record."""

    match_record_dto = __validate_match_record_data(payload)

    with database_session() as session:
        match_record_service = MatchRecordService(session)

        try:
            updated_match_record = match_record_service.update(
                match_record_id,
                match_record_dto,
            )
        except ValueError as error:
            raise __unprocessable(error) from error

        if updated_match_record is None:
            raise __not_found()

        result = match_record_to_dict(updated_match_record)

    return result


@router.delete("/{match_record_id}")
def delete_match_record(
    match_record_id: int,
) -> dict[str, Any]:
    """Delete a match record."""

    with database_session() as session:
        match_record_service = MatchRecordService(session)

        deleted = match_record_service.delete(match_record_id)

        if not deleted:
            raise __not_found()

    return {
        "deleted": True,
        "id": match_record_id,
    }
