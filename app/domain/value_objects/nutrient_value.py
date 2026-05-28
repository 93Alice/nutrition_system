from dataclasses import dataclass
from decimal import Decimal
from typing import Optional

# 營養素值物件（Value Object）：不可變，代表食品的單一營養素測量值
# 對應 food_nutrients 資料表的一列記錄
@dataclass(frozen=True)
class NutrientValue:
    name: str   # 營養素名稱，與 FDA 原始名稱對應，例如「粗蛋白」「鈉」「維生素C」
    value: str  # 原始字串值，保留 FDA 原始資料格式（可能含「<」「微量」等特殊標記）
    unit: str   # 單位，例如「g」「mg」「ug」「kcal」「I.U.」
    analysis_category: str  # 分析項目類別，例如「一般成分」「礦物質」「維生素A」「胺基酸」
    numeric_amount: Optional[Decimal] = None    # 已解析的數值（None 表示無法解析，如「微量」「未檢出」）
    operator: Optional[str] = None            # 比較運算子，目前只有「<」（表示低於偵測極限）

    def is_trace(self) -> bool:
        # 判斷是否為微量：operator 為「<」或數值為 0
        return self.operator == "<" or (self.numeric_amount == 0)