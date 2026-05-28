from abc import ABC, abstractmethod
from typing import List
from app.shared.dtos.raw_food_dto import RawFoodDTO

class IFoodDataGateway(ABC):
    @abstractmethod
    def crawl_food_list(self, target_count: int) -> List[str]:
        pass

    @abstractmethod
    def fetch_food_detail(self, fda_id: str) -> RawFoodDTO:
        pass