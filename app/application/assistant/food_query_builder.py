from __future__ import annotations
from dataclasses import dataclass, field
from typing import FrozenSet, List, Optional, Set

# 食品查詢參數建構器：將結構化意圖轉換為 TopFoodsService 的查詢參數
#
# 核心職責：
#   根據 goals（健康目標）與 constraints（飲食限制）決定：
#   - 使用哪個排行指標（metric）
#   - 使用哪個族群設定（population）
#   - 後過濾條件（PostFilterSpec）

@dataclass
class PostFilterSpec:
    # 後過濾規則：在 TopFoodsService 回傳結果後，進一步篩選符合條件的食品
    min_protein:   Optional[float] = None # 最低蛋白質含量（g/100g）
    min_fiber:     Optional[float] = None  # 最低膳食纖維含量
    max_fiber:     Optional[float] = None  # 最高膳食纖維含量（運動後情境限制高纖，避免腸胃不適）
    max_sodium:    Optional[float] = None  # 最高鈉含量（低鈉目標）
    max_sugar:     Optional[float] = None
    max_calories:  Optional[float] = None # 最高熱量（低熱量目標）
    min_score:     Optional[float] = None  # 最低評分門檻（排除評分太低的食品）

    # 類別白名單/黑名單（確保推薦食品來自適當的類別）
    excluded_categories:            Set[str] = field(default_factory=set)    # 素食時排除肉類、魚貝類
    protein_category_allowlist:     Optional[Set[str]] = None # 高蛋白推薦只從這些類別取

    name_filter_exempt_categories:  Set[str] = field(default_factory=set)
    
    # 名稱關鍵字排除（過濾不適合推薦的加工或濃縮形態）
    excluded_name_keywords:         Set[str] = field(default_factory=set)   # 例如：奶粉、黃豆粉（濃縮形態，數值不具代表性）
    exclude_incomplete_protein:     bool = False   # 排除不完全蛋白質（麵筋、麵腸等）

    exclude_concentrated_forms:     bool = False
    concentrated_name_keywords:     FrozenSet[str] = field(
        default_factory=lambda: frozenset({"奶粉", "豆粉", "乾酪粉", "蛋白粉", "奶酪粉"})
    )
    
# 運動後補充的特殊邏輯（is_post_workout=True 時）：
#   - 蛋白質最低門檻提高至 15g/100g（需要快速補充）
#   - 膳食纖維上限 3g/100g（高纖食品延緩消化，不適合運動後立即補充）
#   - 類別白名單限制在：肉類、魚貝類、蛋類、乳品類（完全蛋白質來源）
#   - 排除不完全蛋白質（麵筋等）

@dataclass
class FoodQueryParams:

    metric:      str              = "score"
    category:    str              = ""
    limit:       int              = 30
    population:  str              = ""
    exclude_dry: bool             = True
    post_filter: PostFilterSpec   = field(default_factory=PostFilterSpec)


_GOAL_TO_METRIC: dict[str, str] = {
    "muscle_gain":          "protein",
    "high_protein":         "protein",
    "athletic_performance": "protein",
    "gut_health":           "fiber",
    "high_fiber":           "fiber",
    "bone_health":          "calcium",
    "immune_boost":         "vitamin_c",
    "diabetes_control":     "low_sugar",
    "low_calorie":          "low_calories",
    "fat_loss":             "low_calories",
    "low_sodium":           "low_sodium",
    "heart_health":         "score",
    "energy_boost":         "score",
    "pregnancy_support":    "score",
    "high_satiety":         "score",
}

_METRIC_PRIORITY: list[str] = [
    "protein",
    "fiber",
    "calcium",
    "vitamin_c",
    "low_sugar",
    "low_calories",
    "low_sodium",
    "score",
]

_POPULATION_HINT_MAP: dict[str, str] = {
    "孕婦":       "孕婦",
    "糖尿病":     "糖尿病",
    "健身增肌":   "健身增肌",
    "慢性腎臟病": "慢性腎臟病",
}

_GOAL_TO_POPULATION: dict[str, str] = {
    "pregnancy_support":    "孕婦",
    "diabetes_control":     "糖尿病",
    "muscle_gain":          "健身增肌",
    "athletic_performance": "健身增肌",
}

_VEGETARIAN_EXCLUDED: Set[str] = {"肉類", "魚貝類"}
_VEGAN_EXCLUDED:      Set[str] = {"肉類", "魚貝類", "蛋類", "乳品類"}

_GENERAL_PROTEIN_ALLOWLIST: Set[str] = {
    "肉類", "魚貝類", "蛋類", "乳品類",
    "豆類",
    "加工調理食品及其他類", 
}


_POST_WORKOUT_PROTEIN_CATEGORIES: Set[str] = {"肉類", "魚貝類", "蛋類", "乳品類"}


_GENERAL_PROTEIN_EXCLUDED_KEYWORDS: Set[str] = {
    "奶粉",     
    "乾酪粉",   
    "黃豆粉",   
    "豆漿粉",   
    "黑豆粉",   
    "綠豆粉",  
    "鯔魚卵",   
    "烤麩",     
    "麵腸",     
    "絞肉",
}

_KEYWORD_EXEMPT_CATEGORIES: Set[str] = set()

_POST_WORKOUT_MAX_FIBER: float = 3.0

_PROTEIN_MIN_GENERAL: float = 10.0
_PROTEIN_MIN_POST_WORKOUT: float = 15.0

_MIN_SCORE_DEFAULT: float = 20.0


class FoodQueryBuilder:

    @staticmethod
    def build(
        goals:               List[str],
        constraints:         List[str],
        population_hint:     Optional[str],
        explicit_population: str = "",
        is_post_workout:     bool = False,
    ) -> FoodQueryParams:
        goals_set       = set(goals)
        constraints_set = set(constraints)
        is_vegan        = "vegan" in constraints_set
        is_vegetarian   = "vegetarian" in constraints_set

        return FoodQueryParams(
            metric=FoodQueryBuilder._resolve_metric(goals_set),
            category="",
            limit=50, 
            population=FoodQueryBuilder._resolve_population(
                goals_set, population_hint, explicit_population
            ),
            exclude_dry=True,
            post_filter=FoodQueryBuilder._build_post_filter(
                goals_set=goals_set,
                constraints_set=constraints_set,
                is_post_workout=is_post_workout,
                is_vegan=is_vegan,
                is_vegetarian=is_vegetarian,
            ),
        )

    @staticmethod
    def _resolve_metric(goals: set[str]) -> str:
        # 指標優先順序（_METRIC_PRIORITY）：
        #   當使用者同時說「增肌」（protein）和「腸道健康」（fiber）時，
        #   依照優先順序選擇 protein（因蛋白質需求更明確）
        # 優先順序：protein > fiber > calcium > vitamin_c > low_sugar > low_calorie > low_sodium > score        
        candidate_metrics: list[str] = [
            _GOAL_TO_METRIC[g]
            for g in goals
            if g in _GOAL_TO_METRIC
        ]
        for m in _METRIC_PRIORITY:
            if m in candidate_metrics:
                return m
        return "score"

    @staticmethod
    def _resolve_population(
        goals:               set[str],
        population_hint:     Optional[str],
        explicit_population: str,
    ) -> str:
        if explicit_population:
            return explicit_population
        if population_hint:
            return _POPULATION_HINT_MAP.get(population_hint, "")
        for goal in goals:
            pop = _GOAL_TO_POPULATION.get(goal)
            if pop:
                return pop
        return ""

    @staticmethod
    def _build_post_filter(
        goals_set:       set[str],
        constraints_set: set[str],
        is_post_workout: bool,
        is_vegan:        bool,
        is_vegetarian:   bool,
    ) -> PostFilterSpec:
        spec = PostFilterSpec()
        is_protein_goal = bool(
            goals_set & {"high_protein", "muscle_gain", "athletic_performance"}
        )

        if "high_satiety" in goals_set:
            spec.min_protein = _max_or(spec.min_protein, 8.0)
            spec.min_fiber   = _max_or(spec.min_fiber, 1.5)

        if is_protein_goal:
            spec.min_protein = _max_or(spec.min_protein, _PROTEIN_MIN_GENERAL)

        if goals_set & {"high_fiber", "gut_health"}:
            spec.min_fiber = _max_or(spec.min_fiber, 3.0)

        if goals_set & {"fat_loss", "low_calorie"}:
            spec.max_calories = _min_or(spec.max_calories, 200.0)

        if "low_sodium" in goals_set or "low_sodium" in constraints_set:
            spec.max_sodium = _min_or(spec.max_sodium, 300.0)

        if goals_set & {"low_sugar", "diabetes_control"} or "low_sugar" in constraints_set:
            spec.max_sugar = _min_or(spec.max_sugar, 10.0)

        if is_vegan:
            spec.excluded_categories.update(_VEGAN_EXCLUDED)
        elif is_vegetarian:
            spec.excluded_categories.update(_VEGETARIAN_EXCLUDED)

        if is_protein_goal and not is_post_workout:
            spec.protein_category_allowlist = _GENERAL_PROTEIN_ALLOWLIST.copy()
            if is_vegan:
                spec.protein_category_allowlist = {"豆類", "加工調理食品及其他類"}
            elif is_vegetarian:
                spec.protein_category_allowlist = {
                    "蛋類", "乳品類", "豆類", "加工調理食品及其他類"
                }

            spec.excluded_name_keywords = _GENERAL_PROTEIN_EXCLUDED_KEYWORDS.copy()
            spec.name_filter_exempt_categories = _KEYWORD_EXEMPT_CATEGORIES.copy()
            spec.exclude_incomplete_protein = True

            spec.min_score = _MIN_SCORE_DEFAULT

        if is_post_workout:
            spec.min_protein = _max_or(spec.min_protein, _PROTEIN_MIN_POST_WORKOUT)

            if not (goals_set & {"high_fiber", "gut_health"}):
                spec.max_fiber = _POST_WORKOUT_MAX_FIBER

            if is_vegan:
                spec.protein_category_allowlist = {"豆類"}
            elif is_vegetarian:
                spec.protein_category_allowlist = {"蛋類", "乳品類", "豆類"}
            else:
                spec.protein_category_allowlist = _POST_WORKOUT_PROTEIN_CATEGORIES.copy()

            spec.excluded_name_keywords = _GENERAL_PROTEIN_EXCLUDED_KEYWORDS.copy()
            spec.name_filter_exempt_categories = _KEYWORD_EXEMPT_CATEGORIES.copy()
            spec.exclude_incomplete_protein = True
            spec.min_score = _MIN_SCORE_DEFAULT

        return spec


def _max_or(current: Optional[float], candidate: float) -> float:
    return candidate if current is None else max(current, candidate)


def _min_or(current: Optional[float], candidate: float) -> float:
    return candidate if current is None else min(current, candidate)