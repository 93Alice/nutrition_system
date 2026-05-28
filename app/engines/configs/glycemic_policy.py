from typing import Dict


class GlycemicPolicy:
    REFINED_STARCH_FACTORS: Dict[str, float] = {
        "穀物類":               0.25,  
        "澱粉類":               0.35,  
        "糕餅點心類":           0.30,  
        "飲料類":               0.20,  
        "加工調理食品及其他類": 0.20,
    }


    NATURAL_SUGAR_DISCOUNT: Dict[str, float] = {
        "水果類": 0.7,   
        "乳品類": 0.75,  
        "豆類":   0.65,  
    }

    @classmethod
    def get_refined_starch_factor(cls, category: str) -> float:
        if not category:
            return 0.0
        for key, factor in cls.REFINED_STARCH_FACTORS.items():
            if key in category:
                return factor
        return 0.0

    @classmethod
    def get_natural_sugar_discount(cls, category: str) -> float:
        if not category:
            return 1.0
        for key, discount in cls.NATURAL_SUGAR_DISCOUNT.items():
            if key in category:
                return discount
        return 1.0

    @classmethod
    def calc_refined_starch_penalty(
        cls,
        total_carb: float,
        fiber:      float,
        sugar:      float,
        category:   str,
        mrv_sugar:  float = 50.0,
    ) -> float:
        factor = cls.get_refined_starch_factor(category)
        if factor <= 0 or mrv_sugar <= 0:
            return 0.0

        refined_starch = max(total_carb - fiber - sugar, 0.0)
        return (refined_starch / mrv_sugar) * factor * 100.0