from dataclasses import dataclass
from datetime import datetime, timezone

from src.schemas.base_dto import BaseDTO


@dataclass(frozen=True)
class FactionDTO(BaseDTO):
    name: str
    description: str | None = None
    start_at: datetime | None = None
    ends_at: datetime | None = None
