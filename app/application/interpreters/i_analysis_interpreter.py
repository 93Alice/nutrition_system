from abc import ABC, abstractmethod
from typing import Dict, Any

from app.engines.schemas.engine_output_dto import ScoringOutput


class IAnalysisInterpreter(ABC):

    @abstractmethod
    def interpret(
        self,
        scoring_output: ScoringOutput,
        calories: float,
        category: str = "",
        population: str = "",
    ) -> Dict[str, Any]:
        pass
