from dataclasses import dataclass, field
from typing import List, Optional
from decimal import Decimal

from app.domain.value_objects.nutrient_value import NutrientValue

# 食品領域實體：系統中所有食品資料的核心物件
# 每筆食品對應台灣 FDA 資料庫的一列記錄（foods 資料表）
@dataclass
class FoodEntity:
    integration_code:    str    # FDA 整合編號，格式為 "f{分類碼}_{序號}"，例如 "f0_30"（大麥仁）
    sample_name_zh:      str    # 食品中文名稱，例如「大麥仁」
    sample_name_en:      Optional[str] = None   # 食品英文名稱（部分食品無英文名）
    category_name:       Optional[str] = None   # 食品分類，例如「穀物類」「肉類」「蔬菜類」等 19 個主類別
    content_description: Optional[str] = None   # 內容物描述，記錄樣品狀態（生/熟/乾燥等）及前處理方式
    common_names:        Optional[str] = None   # 中文俗名（逗號分隔字串），例如「小薏仁,洋薏仁,珍珠薏仁」
    waste_rate:          Decimal = Decimal("0.0")   # 廢棄率（%），指食用前需去除的部分（如骨頭、外殼）
    nutrients:           List[NutrientValue] = field(default_factory=list)  # 該食品的所有營養素值（對應 food_nutrients 資料表）

    def __post_init__(self):
        if not self.integration_code:
            raise ValueError("食品整合編號不得為空")

        if self.waste_rate is None:
            self.waste_rate = Decimal("0.0")
        elif not isinstance(self.waste_rate, Decimal):
            try:
                self.waste_rate = Decimal(str(self.waste_rate))
            except Exception:
                self.waste_rate = Decimal("0.0")

    def find_nutrient(self, *name_keywords: str) -> Optional[NutrientValue]:
        # 透過關鍵字搜尋特定營養素，支援模糊比對（例如搜尋「蛋白」可找到「粗蛋白」）
        for n in self.nutrients:
            if any(keyword in n.name for keyword in name_keywords):
                return n
        return None

    def has_allergen(self, allergen: str) -> bool:
        # 過敏原檢測：在名稱、內容描述、俗名中搜尋過敏原關鍵字
        search_scope = " ".join(filter(None, [
            self.sample_name_zh,
            self.content_description,
            self.common_names,
        ]))
        return allergen in search_scope