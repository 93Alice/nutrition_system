from typing import Any, Dict, List

from app.infrastructure.database.models import FoodORM, FoodNutrientORM
from app.shared.parsing.number_parser import NumberParser
from app.shared.dtos.raw_food_dto import RawFoodDTO


class RawFoodParser:

    @staticmethod
    def parse_to_orm(dto: RawFoodDTO) -> FoodORM:
        data = dto.basic_info

        food_orm = FoodORM(
            integration_code=data.get("integration_code"),
            sample_name_zh=data.get("sample_name_zh"),
            sample_name_en=data.get("sample_name_en"),
            category_name=data.get("category_name"),
            content_description=data.get("content_description"),
            common_names=data.get("common_names"),
            waste_rate=NumberParser.parse_decimal(data.get("waste_rate")),
        )

        food_orm.nutrients = RawFoodParser._parse_nutrients(dto.nutrients)
        return food_orm

    @staticmethod
    def _parse_nutrients(nutrient_list: List[Dict[str, Any]]) -> List[FoodNutrientORM]:
        processed_nutrients = []
        for n in nutrient_list:
            raw_val = NumberParser.parse_raw_value(n.get("value_per_100g"))
            numeric = NumberParser.parse_decimal(raw_val)

            processed_nutrients.append(FoodNutrientORM(
                nutrient_name=n.get("nutrient_name", ""),
                unit=n.get("unit", ""),
                value_per_100g=raw_val,
                numeric_value=numeric,
                standard_deviation=NumberParser.parse_decimal(n.get("standard_deviation")),
                analysis_category=n.get("analysis_category", ""),
            ))
        return processed_nutrients