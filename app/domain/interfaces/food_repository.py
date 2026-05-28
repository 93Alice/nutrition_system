from abc import ABC, abstractmethod
from typing import List, Optional

from app.domain.entities.food import FoodEntity


class IFoodRepository(ABC):

    @abstractmethod
    def get_by_code(self, code: str) -> Optional[FoodEntity]:
        pass

    @abstractmethod
    def get_all(self) -> List[FoodEntity]:
        pass

    @abstractmethod
    def save(self, entity: FoodEntity) -> None:
        pass