from decimal import Decimal
from typing import Optional
from app.domain.entities.food import FoodEntity
from app.domain.value_objects.nutrient_value import NutrientValue
from app.shared.dtos.raw_food_dto import RawFoodDTO
from app.shared.parsing.number_parser import NumberParser


class RawToDomainParser:

    @staticmethod
    def parse(dto: RawFoodDTO) -> FoodEntity:
        data = dto.basic_info

        domain_nutrients = []
        for n in dto.nutrients:
            val_str = NumberParser.parse_raw_value(n.get("value_per_100g"))
            domain_nutrients.append(NutrientValue(
                name=n.get("nutrient_name", ""),
                value=val_str,
                unit=n.get("unit", ""),
                analysis_category=n.get("analysis_category", "Excel來源"),
                numeric_amount=None,
            ))

        return FoodEntity(
            integration_code=data.get("integration_code", ""),
            sample_name_zh=data.get("sample_name_zh", ""),
            sample_name_en=RawToDomainParser._clean_str(data.get("sample_name_en")),
            category_name=RawToDomainParser._clean_str(data.get("category_name")),
            content_description=RawToDomainParser._clean_str(data.get("content_description")),
            common_names=RawToDomainParser._clean_str(data.get("common_names")),
            waste_rate=(
                NumberParser.parse_decimal(data.get("waste_rate")) or Decimal("0.0")
            ),
            nutrients=domain_nutrients,
        )

    @staticmethod
    def _clean_str(val: Optional[object]) -> Optional[str]:
        if val is None:
            return None
        s = str(val).strip()
        if s.upper() == "N/A" or s == "":
            return None
        return s