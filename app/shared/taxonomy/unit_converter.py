from decimal import Decimal
from typing import Union

# 單位換算器：將 FDA 原始單位轉換為評分引擎使用的標準單位
# 標準單位：熱量用 kcal，蛋白質/脂肪/碳水用 g，礦物質/維生素用各自慣用單位

_VITAMIN_A_IU_TO_MCG: float = 0.3

_VITAMIN_D_IU_TO_MCG: float = 0.025

_MG_TO_G: float = 1.0 / 1000.0

_FATTY_ACID_KEYS: frozenset[str] = frozenset({
    "omega3_ala", "omega3_epa", "omega3_dha",
    "omega6_la", "omega6_ara",
    "mufa",
    "saturated_fat",   
    "trans_fat",
})



class UnitConverter:

    @staticmethod
    def to_standard_unit(
        value: Union[float, Decimal],
        nutrient_key: str,
        source_unit: str,
    ) -> float:
        # 主要換算規則：
        #   維生素 A（IU → mcg RAE）：×0.3
        #   維生素 D（IU → mcg）：×0.025
        #   脂肪酸（mg → g）：×0.001（當 FDA 以 mg 記錄時）
        #   胺基酸（mg → g）：×0.001
        # 其他單位直接使用（FDA 大部分已使用正確單位）        
        float_val = float(value) if value is not None else 0.0
        unit_upper = (source_unit or "").strip().upper().replace(".", "")

        if nutrient_key == "vitamin_a" and unit_upper in ("IU", "IU"):
            return float_val * _VITAMIN_A_IU_TO_MCG

        if nutrient_key == "vitamin_d" and unit_upper == "IU":
            return float_val * _VITAMIN_D_IU_TO_MCG

        if nutrient_key in _FATTY_ACID_KEYS and unit_upper == "MG":
            return float_val * _MG_TO_G

        if nutrient_key.startswith("aa_") and unit_upper == "MG":
            return float_val * _MG_TO_G

        return float_val