from typing import List, Tuple
from app.domain.entities.food import FoodEntity

class AllergenPolicy:

    def check(self, food: FoodEntity, user_allergens: List[str]) -> Tuple[bool, str]:
        if not user_allergens:
            return False, ""

        search_scope = f"{food.sample_name_zh} {food.content_description} {food.common_names}"
        
        detected = []
        for allergen in user_allergens:
            if allergen and allergen in search_scope:
                detected.append(allergen)

        if detected:
            allergen_str = "、".join(detected)
            return True, f"【風險預警】此食物包含您的過敏原：{allergen_str}，不建議食用。"

        return False, ""