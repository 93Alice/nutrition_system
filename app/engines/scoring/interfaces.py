from abc import ABC, abstractmethod
from app.engines.schemas.engine_dto import EngineFoodInput

class IScoringModel(ABC):

    @abstractmethod
    def calculate_score(
        self,
        data:       EngineFoodInput,
        category:   str = "",
        population: str = "",
    ):
        pass