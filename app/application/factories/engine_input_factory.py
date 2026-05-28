from typing import List

from app.application.factories.engine_input_mapper import EngineInputMapper
from app.domain.value_objects.nutrient_value import NutrientValue
from app.engines.schemas.engine_dto import EngineFoodInput


class EngineInputFactory:


    def create_input(
        self,
        integration_code: str,
        nutrients: List[NutrientValue],
    ) -> EngineFoodInput:

        return EngineInputMapper.from_nutrients(
            integration_code=integration_code,
            nutrients=nutrients,
        )
