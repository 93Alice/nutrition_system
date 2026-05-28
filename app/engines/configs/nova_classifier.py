from dataclasses import dataclass
from typing import Dict, Optional

@dataclass(frozen=True)
class NovaLevel:
    level:       int
    label:       str
    description: str
    base_penalty: float
    risk_label:  str


# NOVA 食品加工程度分類系統
# NOVA 由巴西聖保羅大學 Monteiro 教授團隊提出（2016），將食品分為四級：
#   NOVA 1：未加工或最低度加工（新鮮蔬果、生鮮肉類、蛋、牛奶等）
#   NOVA 2：廚房用加工食材（植物油、糖、鹽、麵粉等，從 NOVA 1 提取）
#   NOVA 3：加工食品（在 NOVA 1 基礎上加鹽/糖/油保存，成分仍可辨識）
#   NOVA 4：超加工食品（工業化配方，含乳化劑、香精、防腐劑等添加物）
# 參考文獻：Monteiro et al. Public Health Nutr. 2018; IARC Monographs Vol. 9

# 各等級基礎懲罰分（加入最終評分計算）
NOVA_1 = NovaLevel(
    level=1,
    label="未加工 / 最低度加工",
    description="新鮮食材，未經工業加工或僅有乾燥、冷凍、切割等物理處理",
    base_penalty=0.0,
    risk_label="lowest_processing",
)

NOVA_2 = NovaLevel(
    level=2,
    label="廚房用加工食材",
    description="由 NOVA 1 提取的食材（油、糖、鹽、麵粉），單獨食用量少",
    base_penalty=0.0,
    risk_label="minimal_processing",
)

NOVA_3 = NovaLevel(
    level=3,
    label="加工食品",
    description="在 NOVA 1 基礎上加入鹽、糖、油脂等保存，成分仍可辨識",
    base_penalty=6.0,
    risk_label="processed",
)

NOVA_4 = NovaLevel(
    level=4,
    label="超加工食品",
    description="工業化配方生產，含多種添加物，鮮少含有完整食材",
    base_penalty=18.0,
    risk_label="ultra_processed",
)

# 分類邏輯：依 FDA 食品分類（category_name）推斷 NOVA 等級
# 優先順序：NOVA 4 特徵類別 → NOVA 1 原型食材類別 → NOVA 2 → NOVA 3 → 預設 NOVA 1

_NOVA_4_KEYWORDS: Dict[str, str] = {
    "糕餅點心類":         "工業化烘焙製品，含多種添加物",
    "飲料類":             "含糖飲料含乳化劑、香料、防腐劑",
    "糖類":               "精製糖或糖漿製品",
}

_NOVA_3_KEYWORDS: Dict[str, str] = {
    "調味料及香辛料類":   "含鹽/糖/醋等保存成分",
    "加工調理食品及其他類":           "加熱即食，但成分仍可辨識",
}

_NOVA_1_KEYWORDS: Dict[str, str] = {
    "蔬菜類":    "新鮮蔬菜",
    "水果類":    "新鮮水果",
    "菇類":      "新鮮菇類",
    "藻類":      "新鮮或乾燥藻類",
    "穀物類":    "未加工穀物",
    "豆類":      "未加工豆類",
    "肉類":      "生鮮肉品",
    "魚貝類":    "生鮮魚貝",
    "蛋類":      "新鮮雞蛋",
    "乳品類":    "牛奶或優格（最低度加工）",
    "堅果及種子類": "未加工堅果",
}

_NOVA_2_KEYWORDS: Dict[str, str] = {
    "油脂類": "植物油或動物油脂",
    "澱粉類": "精製澱粉（太白粉等）",
}

_UPF_CONTENT_SIGNALS: frozenset[str] = frozenset({
    "添加物", "香料", "乳化劑", "防腐劑", "色素", "增稠劑", "人工",
    "即食", "沖泡", "三合一", "調理包", "冷凍包裝",
})



class NovaClassifier:

    @classmethod
    def classify(
        cls,
        category: str,
        content_description: Optional[str] = None,
        sample_name: Optional[str] = None,
    ) -> NovaLevel:
        if not category:
            return NOVA_1

        for keyword in _NOVA_4_KEYWORDS:
            if keyword in category:
                return NOVA_4

        for keyword in _NOVA_1_KEYWORDS:
            if keyword in category:
                return NOVA_1

        for keyword in _NOVA_2_KEYWORDS:
            if keyword in category:
                return NOVA_2

        for keyword in _NOVA_3_KEYWORDS:
            if keyword in category:
                return NOVA_3

        if "加工調理" in category or "其他類" in category:
            return cls._classify_processed_food(content_description, sample_name)

        # 優先級 6：預設 NOVA 1
        return NOVA_1

    @classmethod
    def _classify_processed_food(
        cls,
        content_description: Optional[str],
        sample_name: Optional[str],
    ) -> NovaLevel:
        combined = " ".join(filter(None, [content_description, sample_name]))

        if any(signal in combined for signal in _UPF_CONTENT_SIGNALS):
            return NOVA_4

        return NOVA_3

    @classmethod
    def get_penalty(
        cls,
        category: str,
        content_description: Optional[str] = None,
        sample_name: Optional[str] = None,
    ) -> float:
        nova = cls.classify(category, content_description, sample_name)
        return nova.base_penalty

    @classmethod
    def get_level(
        cls,
        category: str,
        content_description: Optional[str] = None,
    ) -> int:
        return cls.classify(category, content_description).level