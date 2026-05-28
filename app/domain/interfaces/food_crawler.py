from abc import ABC, abstractmethod
from app.shared.dtos.raw_food_dto import RawFoodDTO

class IFoodCrawler(ABC):
    @abstractmethod
    def crawl_food_detail(self, fda_id: str) -> RawFoodDTO:
        pass