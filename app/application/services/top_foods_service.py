from __future__ import annotations
import logging
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Set, Tuple
from app.application.factories.engine_input_mapper import EngineInputMapper
from app.domain.entities.food import FoodEntity
from app.domain.interfaces.food_repository import IFoodRepository
from app.domain.services.scoring_policy import ScoringPolicy
from app.engines.configs.normalization_profile import NormalizationProfile
from app.engines.configs.ranking_guard import (
    CategoryExclusionGuard,
    DeduplicationGuard,
    SampleState,
    SampleStateGuard,
)
from app.engines.schemas.engine_dto import EngineFoodInput
from app.engines.scoring_engine import ScoringEngine

logger = logging.getLogger(__name__)

# Top N 食品排行榜服務：批次評分並排行前 N 名食品
#
# 支援的排行指標（metric）：
#   score        → 綜合營養評分（預設）
#   protein      → 高蛋白
#   fiber        → 高膳食纖維
#   calcium      → 高鈣
#   iron         → 高鐵
#   potassium    → 高鉀
#   vitamin_c    → 高維生素 C
#   vitamin_d    → 高維生素 D
#   low_sodium   → 低鈉（升序排列）
#   low_sugar    → 低糖（升序排列）
#   low_calories → 低熱量（升序排列）
#
# 資料處理流程（含品質控制）：
#   原始資料庫（~2,213 筆）
#     → [去重] DeduplicationGuard（排除重複年度/月份取樣）
#     → [類別排除] CategoryExclusionGuard（排除天然霸榜的不適用類別）
#     → [使用者類別篩選]（可選，如只看「蔬菜類」）
#     → [樣品狀態過濾] SampleStateGuard（預設排除乾燥食品）
#     → [批次評分] ExtendedNRFModel × NormalizationProfile
#     → [依指標排序]
#     → [回傳 Top N]

@dataclass(frozen=True)
class MetricSpec:
    label:     str
    extractor: Callable[[EngineFoodInput, float], float]
    ascending: bool = False


_METRIC_REGISTRY: Dict[str, MetricSpec] = {
    # MetricSpec 定義每個指標的：
    #   label     → 中文名稱（顯示用）
    #   extractor → 從 EngineFoodInput 取得排序值的函式
    #   ascending → False=降序（越高越好），True=升序（越低越好）    
    "score":        MetricSpec("營養評分",  lambda inp, sc: sc,            ascending=False),
    "protein":      MetricSpec("蛋白質",    lambda inp, sc: inp.protein,   ascending=False),
    "fiber":        MetricSpec("膳食纖維",  lambda inp, sc: inp.fiber,     ascending=False),
    "calcium":      MetricSpec("鈣",        lambda inp, sc: inp.calcium,   ascending=False),
    "iron":         MetricSpec("鐵",        lambda inp, sc: inp.iron,      ascending=False),
    "potassium":    MetricSpec("鉀",        lambda inp, sc: inp.potassium, ascending=False),
    "vitamin_c":    MetricSpec("維生素C",   lambda inp, sc: inp.vitamin_c, ascending=False),
    "vitamin_d":    MetricSpec("維生素D",   lambda inp, sc: inp.vitamin_d, ascending=False),
    "low_sodium":   MetricSpec("低鈉",      lambda inp, sc: inp.sodium,    ascending=True),
    "low_sugar":    MetricSpec("低糖",      lambda inp, sc: inp.sugar,     ascending=True),
    "low_calories": MetricSpec("低熱量",    lambda inp, sc: inp.calories,  ascending=True),
}

DEFAULT_METRIC = "score"

_DEFAULT_ALLOWED_STATES: Set[SampleState] = {
    SampleState.RAW,
    SampleState.COOKED,
    SampleState.OTHER,
}


def list_available_metrics() -> List[Dict[str, str]]:
    return [{"value": k, "label": v.label} for k, v in _METRIC_REGISTRY.items()]



@dataclass(frozen=True)
class TopFoodItem:
    rank:             int
    integration_code: str
    sample_name_zh:   str
    category_name:    Optional[str]
    score:            float
    grade:            str
    calories:         float
    protein:          float
    fiber:            float
    sodium:           float


@dataclass(frozen=True)
class RankingAudit:
    total_in_db:              int
    after_dedup:              int
    after_category_exclude:   int
    after_state_filter:       int
    after_scoring:            int
    excluded_duplicate_count: int
    excluded_category_names:  List[str]
    excluded_dry_count:       int
    dry_filter_applied:       bool


@dataclass(frozen=True)
class TopFoodsResult:
    metric:          str
    category_filter: Optional[str]
    population:      str
    audit:           RankingAudit
    items:           List[TopFoodItem] = field(default_factory=list)



class TopFoodsService:
    MIN_CALORIES_GUARD = 1.0  # 排除熱量 < 1 kcal/100g 的食品（資料異常值）

    def __init__(
        self,
        food_repo:      IFoodRepository,
        scoring_engine: ScoringEngine,
        get_profile:    Callable[[], NormalizationProfile],
    ) -> None:
        self._repo        = food_repo
        self._engine      = scoring_engine
        self._get_profile = get_profile


    def get_top_foods(
        self,
        metric:      str           = DEFAULT_METRIC,
        category:    Optional[str] = None,
        limit:       int           = 10,
        population:  str           = "",
        exclude_dry: bool          = True,
    ) -> TopFoodsResult:
        # RankingAudit 提供完整的透明度資訊，讓使用者了解：
        #   - 原始資料庫有多少筆
        #   - 每個過濾步驟排除了多少筆及原因      
        metric_spec = _METRIC_REGISTRY.get(metric)
        if metric_spec is None:
            logger.warning("[TopFoodsService] 未知指標 %r，退回 %r", metric, DEFAULT_METRIC)
            metric      = DEFAULT_METRIC
            metric_spec = _METRIC_REGISTRY[DEFAULT_METRIC]

        limit = max(1, min(limit, 100))

        all_foods   = self._repo.get_all()
        total_in_db = len(all_foods)

        foods_deduped, dup_count = DeduplicationGuard.deduplicate(all_foods)
        after_dedup = len(foods_deduped)

        foods_cat_filtered, excluded_cats = CategoryExclusionGuard.filter(
            foods_deduped, metric
        )
        after_category_exclude = len(foods_cat_filtered)

        if category:
            foods_cat_filtered = [
                f for f in foods_cat_filtered
                if f.category_name and category in f.category_name
            ]

        allowed_states = _DEFAULT_ALLOWED_STATES if exclude_dry else None
        foods_state_filtered, state_map = SampleStateGuard.filter(
            foods_cat_filtered, allowed_states
        )
        dry_count = sum(
            1 for f in foods_cat_filtered
            if state_map.get(f.integration_code) == SampleState.DRY
        )
        after_state_filter = len(foods_state_filtered)

        profile = self._get_profile()
        scored: List[Tuple[FoodEntity, EngineFoodInput, float]] = []

        for food in foods_state_filtered:
            result = self._score_one(food, population, profile)
            if result is None:
                continue
            engine_input, final_score = result
            scored.append((food, engine_input, final_score))

        after_scoring = len(scored)

        scored.sort(
            key=lambda t: metric_spec.extractor(t[1], t[2]),
            reverse=(not metric_spec.ascending),
        )

        items = [
            self._build_item(rank=i + 1, food=f, engine_input=inp, score=sc)
            for i, (f, inp, sc) in enumerate(scored[:limit])
        ]

        audit = RankingAudit(
            total_in_db=total_in_db,
            after_dedup=after_dedup,
            after_category_exclude=after_category_exclude,
            after_state_filter=after_state_filter,
            after_scoring=after_scoring,
            excluded_duplicate_count=dup_count,
            excluded_category_names=sorted(excluded_cats),
            excluded_dry_count=dry_count,
            dry_filter_applied=exclude_dry,
        )

        return TopFoodsResult(
            metric=metric,
            category_filter=category,
            population=population or "一般成人",
            audit=audit,
            items=items,
        )


    def _score_one(
        self,
        food:       FoodEntity,
        population: str,
        profile:    NormalizationProfile,
    ) -> Optional[Tuple[EngineFoodInput, float]]:
        try:
            engine_input = EngineInputMapper.from_entity(food)
        except Exception as exc:
            logger.debug(
                "[TopFoodsService] DTO 建立失敗 (%s): %s",
                food.integration_code, exc,
            )
            return None

        if engine_input.calories < self.MIN_CALORIES_GUARD:
            return None

        try:
            output = self._engine.execute(
                data=engine_input,
                category=food.category_name or "",
                population=population,
                profile=profile,
            )
            return engine_input, output.final_score
        except Exception as exc:
            logger.debug(
                "[TopFoodsService] 評分失敗 (%s): %s",
                food.integration_code, exc,
            )
            return None

    @staticmethod
    def _build_item(
        rank:         int,
        food:         FoodEntity,
        engine_input: EngineFoodInput,
        score:        float,
    ) -> TopFoodItem:
        grade, _ = ScoringPolicy.classify_grade(score)
        return TopFoodItem(
            rank=rank,
            integration_code=food.integration_code,
            sample_name_zh=food.sample_name_zh,
            category_name=food.category_name,
            score=round(score, 1),
            grade=grade,
            calories=round(engine_input.calories, 1),
            protein=round(engine_input.protein, 1),
            fiber=round(engine_input.fiber, 1),
            sodium=round(engine_input.sodium, 1),
        )