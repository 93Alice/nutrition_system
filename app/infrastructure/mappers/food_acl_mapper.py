from app.domain.entities.food import FoodEntity
from app.domain.value_objects.nutrient_value import NutrientValue
from app.infrastructure.database.models import FoodORM
from decimal import Decimal

# 防腐層映射器（Anti-Corruption Layer Mapper）
# 職責：將資料庫 ORM 物件（FoodORM）轉換為領域實體（FoodEntity）
# 設計原則：領域層不應知道資料庫的存在；此映射器是兩者間的橋樑
# 轉換重點：
#   - numeric_value（ORM Decimal）→ numeric_amount（Domain Optional[Decimal]）
#   - ORM None 值 → Domain 合法預設值（如 waste_rate 預設為 Decimal("0.0")）

class FoodAclMapper:

    @staticmethod
    def to_domain(orm: FoodORM) -> FoodEntity:
        domain_nutrients = [
            NutrientValue(
                name=n.nutrient_name,
                value=n.value_per_100g,
                unit=n.unit or "",
                analysis_category=n.analysis_category or "",
                numeric_amount=(
                    Decimal(str(n.numeric_value))
                    if n.numeric_value is not None else None
                ),
            )
            for n in orm.nutrients
        ]

        return FoodEntity(
            integration_code=orm.integration_code,
            sample_name_zh=orm.sample_name_zh,
            sample_name_en=orm.sample_name_en,
            category_name=orm.category_name,
            content_description=orm.content_description,
            common_names=orm.common_names,
            waste_rate=orm.waste_rate if orm.waste_rate is not None else Decimal("0.0"),
            nutrients=domain_nutrients,
        )
