import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from src.api.controllers.campaign_controller import router as campaign_router
from src.api.controllers.faction_controller import router as faction_router
from src.api.controllers.mission_controller import router as mission_router
from src.api.controllers.mission_participant_controller import router as mission_participant_router
from src.api.controllers.match_record_controller import router as match_record_router
from src.api.controllers.leaderboard_controller import router as leaderboard_router
from src.api.controllers.player_controller import router as player_router


logger = logging.getLogger(__name__)

app = FastAPI(
    title="Dawn of War Campaign Creator API",
    version="1.0.0",
    description="REST API for managing Dawn of War Titanium Wars - campaign creator",
    docs_url="/docs",
    redoc_url="/redoc",
)


@app.get("/")
def home():
    return {"message": "Welcome to Dawn of War Campaign Creator"}


@app.get("/health")
def health():
    return {"status": "ok"}


app.include_router(
    campaign_router,
    prefix="/api/v1",
)

app.include_router(
    faction_router,
    prefix="/api/v1",
)

app.include_router(
    mission_router,
    prefix="/api/v1",
)

app.include_router(
    mission_participant_router,
    prefix="/api/v1",
)

app.include_router(
    match_record_router,
    prefix="/api/v1",
)

app.include_router(
    leaderboard_router,
    prefix="/api/v1",
)

app.include_router(
    player_router,
    prefix="/api/v1",
)


@app.exception_handler(IntegrityError)
def integrity_error_handler(
    request: Request,
    exc: IntegrityError,
) -> JSONResponse:
    logger.warning("Database integrity error", exc_info=exc)

    return JSONResponse(
        status_code=409,
        content={"detail": "The operation conflicts with a database constraint."},
    )


@app.exception_handler(SQLAlchemyError)
def database_error_handler(
    request: Request,
    exc: SQLAlchemyError,
) -> JSONResponse:
    logger.error("Database operation failed", exc_info=exc)

    return JSONResponse(
        status_code=500,
        content={"detail": "An internal database error occurred."},
    )
