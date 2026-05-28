from typing import Dict, List
from app.domain.entities.food import FoodEntity

class FoodFilter:

    @staticmethod
    def exclude_by_allergens(
        foods: List[FoodEntity],
        allergens: List[str],
    ) -> List[FoodEntity]:
        if not allergens:
            return foods

        def is_safe(food: FoodEntity) -> bool:
            search_scope = " ".join(filter(None, [
                food.sample_name_zh,
                food.content_description,
                food.common_names,
            ]))
            return not any(a in search_scope for a in allergens if a)

        return [food for food in foods if is_safe(food)]

    @staticmethod
    def filter_by_category(
        foods: List[FoodEntity],
        category: str,
    ) -> List[FoodEntity]:
        if not category:
            return foods

        return [
            food for food in foods
            if food.category_name and category in food.category_name
        ]

    @staticmethod
    def filter_by_min_score(
        foods: List[FoodEntity],
        scores: Dict[str, float],
        min_score: float,
    ) -> List[FoodEntity]:
        return [
            food for food in foods
            if scores.get(food.integration_code, 0.0) >= min_score
        ]
