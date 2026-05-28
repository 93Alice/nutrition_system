import logging
from typing import List

from app.domain.entities.food import FoodEntity
from app.domain.value_objects.nutrient_value import NutrientValue
from app.engines.schemas.engine_dto import EngineFoodInput
from app.shared.parsing.number_parser import NumberParser
from app.shared.taxonomy.nutrient_taxonomy import NutrientTaxonomy
from app.shared.taxonomy.unit_converter import UnitConverter

# EngineFoodInput 映射器：將領域實體（FoodEntity）轉換為評分引擎所需的輸入格式
#
# 核心挑戰：
#   - FoodEntity 的 nutrients 是一個扁平清單（List[NutrientValue]）
#   - EngineFoodInput 是一個有明確欄位名稱的結構化物件
#   - 需要處理：名稱映射、單位換算、優先順序選擇、遺失值補零
#
# 處理流程：
#   1. 初始化所有欄位為 0.0（避免因缺少某項營養素而崩潰）
#   2. 遍歷每個 NutrientValue：
#      a. 透過 NutrientTaxonomy.resolve_name 將 FDA 名稱轉為標準鍵名
#      b. 若有優先順序規則（如 vitamin_a），比較當前優先度與已填入的優先度
#         只有更高優先度的值才覆蓋（避免用 IU 值覆蓋更精確的 mcg RAE 值）
#      c. 透過 UnitConverter 換算至標準單位
#   3. 建立 EngineFoodInput（frozen dataclass）

logger = logging.getLogger(__name__)

_ALL_ENGINE_FIELDS: frozenset[str] = frozenset({
    "calories",
    "protein", "fiber",
    "vitamin_a", "vitamin_c", "calcium", "iron", "potassium", "magnesium",
    "vitamin_b1", "vitamin_b2", "niacin", "folate", "vitamin_d", "zinc", "phosphorus",
    "saturated_fat", "sugar", "sodium", "cholesterol", "trans_fat",
    "omega3_ala", "omega3_epa", "omega3_dha",
    "omega6_la", "omega6_ara", "mufa", "total_fat",
    "total_carb",
    "aa_thr", "aa_val", "aa_met", "aa_ile",
    "aa_leu", "aa_phe", "aa_lys", "aa_trp",
    "moisture",
})


class EngineInputMapper:

    @staticmethod
    def from_entity(food_entity: FoodEntity) -> EngineFoodInput:
        # 從 FoodEntity 轉換（通常用於即時查詢）
        return EngineInputMapper.from_nutrients(
            integration_code=food_entity.integration_code,
            nutrients=food_entity.nutrients,
        )

    @staticmethod
    def from_nutrients(
        integration_code: str,
        nutrients: List[NutrientValue],
    ) -> EngineFoodInput:
        # 從原始 NutrientValue 清單轉換（核心邏輯）
        # priority_filled 記錄每個標準鍵名已填入的優先度
        # 避免同一食品有多筆同名營養素時（如 vitamin_a 有 IU 和 mcg 兩筆）取到錯誤的值        
        data: dict[str, float] = {field: 0.0 for field in _ALL_ENGINE_FIELDS}
        priority_filled: dict[str, int] = {} 

        for n in nutrients:
            std_key = NutrientTaxonomy.resolve_name(n.name)

            if std_key not in _ALL_ENGINE_FIELDS:
                continue

            if NutrientTaxonomy.has_priority_rule(std_key):
                curr_priority = NutrientTaxonomy.get_priority_index(n.name, std_key)
                prev_priority = priority_filled.get(std_key, 9999)
                if curr_priority >= prev_priority:
                    continue
                priority_filled[std_key] = curr_priority

            raw_val = getattr(n, "numeric_amount", None)
            if raw_val is None:
                raw_val = NumberParser.parse_decimal(n.value)
            if raw_val is None:
                continue
            
            data[std_key] = UnitConverter.to_standard_unit(
                value=raw_val,
                nutrient_key=std_key,
                source_unit=n.unit or "",
            )

        try:
            return EngineFoodInput(
                id=integration_code,
                calories=data["calories"],
                protein=data["protein"],
                fiber=data["fiber"],
                vitamin_a=data["vitamin_a"],
                vitamin_c=data["vitamin_c"],
                calcium=data["calcium"],
                iron=data["iron"],
                potassium=data["potassium"],
                magnesium=data["magnesium"],
                vitamin_b1=data["vitamin_b1"],
                vitamin_b2=data["vitamin_b2"],
                niacin=data["niacin"],
                folate=data["folate"],
                vitamin_d=data["vitamin_d"],
                zinc=data["zinc"],
                phosphorus=data["phosphorus"],
                saturated_fat=data["saturated_fat"],
                sugar=data["sugar"],
                sodium=data["sodium"],
                cholesterol=data["cholesterol"],
                trans_fat=data["trans_fat"],
                omega3_ala=data["omega3_ala"],
                omega3_epa=data["omega3_epa"],
                omega3_dha=data["omega3_dha"],
                omega6_la=data["omega6_la"],
                omega6_ara=data["omega6_ara"],
                mufa=data["mufa"],
                total_fat=data["total_fat"],
                total_carb=data["total_carb"],
                aa_thr=data["aa_thr"],
                aa_val=data["aa_val"],
                aa_met=data["aa_met"],
                aa_ile=data["aa_ile"],
                aa_leu=data["aa_leu"],
                aa_phe=data["aa_phe"],
                aa_lys=data["aa_lys"],
                aa_trp=data["aa_trp"],
                moisture=data["moisture"],
            )
        except TypeError as exc:
            logger.error(
                "[EngineInputMapper] 建立 EngineFoodInput 失敗（%s）：%s",
                integration_code, exc,
            )
            raise
