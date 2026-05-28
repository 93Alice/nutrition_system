from __future__ import annotations
import re
from enum import Enum, auto
from typing import Dict, FrozenSet, List, Optional, Set, Tuple
from app.domain.entities.food import FoodEntity

# 排行榜品質守衛（Ranking Guards）：確保排行榜結果具有實際參考價值

# ── SampleStateGuard：樣品狀態分類 ──────────────────────────────────────
# 問題：乾燥/脫水食品（如魚乾、肉乾）每 100g 的數值因水分移除而大幅濃縮
#       若與生鮮食品混排，乾燥食品會因數值偏高而虛假霸榜
# 解法：分類樣品狀態，排行時預設排除乾燥食品

# 分類邏輯（依優先順序）：
#   1. 解析 content_description 中的「樣品狀態」欄位
#   2. 若描述包含「乾貨」「乾燥」「脫水」→ DRY
#   3. 若名稱含「魚乾」「肉乾」「海苔」「魷魚絲」等 → DRY
#   4. 若名稱以「乾」或「干」結尾 → DRY（但排除「干貝醬」等誤判）
#   5. 其他 → RAW / COOKED / OTHER

# ── DeduplicationGuard：去重處理 ──────────────────────────────────────
# 問題：FDA 資料庫對同一食品有多版本記錄：
#   ① 多年度取樣：「高筋麵粉」「高筋麵粉(2021年取樣)」→ 保留最新版本（編號最大者）
#   ② 多月份取樣：「小白菜(1月取樣)」「小白菜(3月取樣)」→ 保留初始主條目（編號最小者）
# 去重方式：移除名稱中的取樣年份/月份後綴，按（類別 + 基礎名稱）分組

# ── CategoryExclusionGuard：類別排除 ──────────────────────────────────
# 問題：某些類別在特定指標中天然霸榜，但不代表這些食品適合作為主要攝取來源
# 例如：「蛋白質」排行中，調味料類（如「海苔醬」「醬油粉」）蛋白質含量極高
#        但這些食品每次實際攝取量僅數克，實用性低

class SampleState(Enum):
    RAW    = auto()   
    COOKED = auto()   
    DRY    = auto()   
    OTHER  = auto()   


_DRY_CONTENT_KEYWORDS: FrozenSet[str] = frozenset({
    "乾貨", "乾燥", "脫水", "脫水性植物蛋白質",
})

_DRY_NAME_KEYWORDS: FrozenSet[str] = frozenset({
    "魚干", "魚乾",       
    "蝦干", "蝦乾",      
    "肉乾", "肉干",       
    "海苔",              
    "魷魚絲",            
    "干（乾）",          
})


_DRY_NAME_SUFFIX_PATTERN = re.compile(r"[干乾]$")

_DRY_NAME_FALSE_POSITIVES: FrozenSet[str] = frozenset({
    "干貝菇", "干貝醬", "干貝(冷凍)",
})

_COOKED_KEYWORDS: FrozenSet[str] = frozenset({
    "熟", "烤", "炸", "蒸", "煮", "燙", "烘烤過",
    "以紅茶葉薰烤", "加鹽水煮", "快煮即食", "水煮", "用電鍋烹煮",
})

_RAW_KEYWORDS: FrozenSet[str] = frozenset({"生"})

_STATE_PATTERN = re.compile(r"樣品狀態:([^;]+)")



class SampleStateGuard:

    @staticmethod
    def classify(food: FoodEntity) -> SampleState:
        desc = food.content_description or ""
        m = _STATE_PATTERN.search(desc)

        if m:
            state_str = m.group(1)
            primary_state = state_str.split(",")[0].strip()

            if any(k in primary_state for k in _DRY_CONTENT_KEYWORDS):
                return SampleState.DRY
            if any(k in primary_state for k in _COOKED_KEYWORDS):
                return SampleState.COOKED
            if any(k in primary_state for k in _RAW_KEYWORDS):
                if SampleStateGuard._name_is_dry(food.sample_name_zh):
                    return SampleState.DRY
                return SampleState.RAW

        if SampleStateGuard._name_is_dry(food.sample_name_zh):
            return SampleState.DRY

        return SampleState.OTHER

    @staticmethod
    def _name_is_dry(name: str) -> bool:
        if not name:
            return False

        if name in _DRY_NAME_FALSE_POSITIVES:
            return False

        if any(k in name for k in _DRY_NAME_KEYWORDS):
            return True

        base_name = re.sub(r"\([^)]*\)", "", name).strip()
        if _DRY_NAME_SUFFIX_PATTERN.search(base_name):
            return True

        return False

    @staticmethod
    def filter(
        foods:          List[FoodEntity],
        allowed_states: Optional[Set[SampleState]] = None,
    ) -> Tuple[List[FoodEntity], Dict[str, SampleState]]:
        state_map: Dict[str, SampleState] = {
            food.integration_code: SampleStateGuard.classify(food)
            for food in foods
        }

        if allowed_states is None:
            return foods, state_map

        filtered = [
            food for food in foods
            if state_map[food.integration_code] in allowed_states
        ]
        return filtered, state_map



_SAMPLING_SUFFIX = re.compile(r"\(\d{4}年取樣\)|\(\d+月取樣\)")


class DeduplicationGuard:

    @staticmethod
    def _base_name(name: str) -> str:
        return _SAMPLING_SUFFIX.sub("", name).strip()

    @staticmethod
    def _code_number(integration_code: str) -> int:
        try:
            return int(integration_code.split("_")[1])
        except (IndexError, ValueError):
            return 0

    @staticmethod
    def _is_month_sampled_group(members: List[FoodEntity]) -> bool:
        return any(
            re.search(r"\(\d+月取樣\)", food.sample_name_zh)
            for food in members
        )

    @staticmethod
    def deduplicate(
        foods: List[FoodEntity],
    ) -> Tuple[List[FoodEntity], int]:
        groups: Dict[Tuple[str, str], List[FoodEntity]] = {}
        for food in foods:
            cat  = food.category_name or ""
            base = DeduplicationGuard._base_name(food.sample_name_zh)
            key  = (cat, base)
            groups.setdefault(key, []).append(food)

        result: List[FoodEntity] = []
        excluded_count = 0

        for group in groups.values():
            if len(group) == 1:
                result.append(group[0])
                continue

            if DeduplicationGuard._is_month_sampled_group(group):
                representative = min(
                    group,
                    key=lambda f: DeduplicationGuard._code_number(f.integration_code),
                )
            else:
                representative = max(
                    group,
                    key=lambda f: DeduplicationGuard._code_number(f.integration_code),
                )

            result.append(representative)
            excluded_count += len(group) - 1

        return result, excluded_count



_METRIC_CATEGORY_EXCLUSIONS: Dict[str, FrozenSet[str]] = {
    "protein":      frozenset({"調味料及香辛料類", "藻類"}),   # 蛋白質排行排除調味料與藻類
    "low_calories": frozenset({"油脂類"}),                     # 低熱量排行排除純油脂（數值失真）
    "low_sodium":   frozenset({"調味料及香辛料類"}),            # 低鈉排行排除調味料
    "low_sugar":    frozenset({"糖類"}),                        # 低糖排行排除糖類
}

_GLOBAL_CATEGORY_EXCLUSIONS: FrozenSet[str] = frozenset()


class CategoryExclusionGuard:

    @staticmethod
    def get_excluded_categories(metric: str) -> FrozenSet[str]:
        metric_specific = _METRIC_CATEGORY_EXCLUSIONS.get(metric, frozenset())
        return _GLOBAL_CATEGORY_EXCLUSIONS | metric_specific

    @staticmethod
    def filter(
        foods:  List[FoodEntity],
        metric: str,
    ) -> Tuple[List[FoodEntity], FrozenSet[str]]:
        excluded_cats = CategoryExclusionGuard.get_excluded_categories(metric)
        if not excluded_cats:
            return foods, excluded_cats

        filtered = [
            food for food in foods
            if food.category_name not in excluded_cats
        ]
        return filtered, excluded_cats