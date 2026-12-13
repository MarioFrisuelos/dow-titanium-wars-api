from abc import ABC, abstractmethod
from typing import Generic, TypeVar, Any

from src.models.base import Base
from src.schemas.base_dto import BaseDTO


CreateDTO = TypeVar("CreateDTO", bound=BaseDTO)
Model = TypeVar("Model", bound=Base)


class CRUDActions(ABC, Generic[CreateDTO, Model]):
    @abstractmethod
    def create(self, data: CreateDTO) -> Model:
        pass

    @abstractmethod
    def list_all(self) -> list[Model]:
        pass

    @abstractmethod
    def get(self, id: Any) -> Model | None:
        pass

    @abstractmethod
    def update(
        self,
        id: Any,
        data: CreateDTO,
    ) -> Model | None:
        pass

    @abstractmethod
    def delete(self, id: Any) -> bool:
        pass
