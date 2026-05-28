import logging
import statistics
from datetime import datetime, timezone
from typing import List, Optional

from app.domain.interfaces.food_repository import IFoodRepository
from app.application.factories.engine_input_mapper import EngineInputMapper
from app.engines.schemas.engine_dto import EngineFoodInput
from app.engines.scoring.interfaces import IScoringModel
from app.engines.configs.normalization_profile import NormalizationProfile, TAIWAN_FDA_FALLBACK

# 標準化服務：動態計算 NormalizationProfile，使評分具有「相對意義」
#
# 為什麼需要動態標準化？
#   - ExtendedNRFModel 的原始分數（raw score）是無量綱的累積值（可能 > 1000 或 < 0）
#   - 看到 "score=847" 沒有意義；需要轉換為 0–100 的直覺分數
#   - 透過計算整個資料庫的分數分布，可確保 50 分 = 中位數食品的水準
#
# 初始化流程（應用程式啟動時執行）：
#   1. 取得所有食品實體（約 2,213 筆）
#   2. 對每筆食品計算 raw_score（使用 ExtendedNRFModel，不含標準化）
#   3. 統計分布（P5、P50、P95、mean、stdev、skew）
#   4. 快取為 NormalizationProfile，供後續評分使用
#
# Fallback 機制：
#   - 若資料庫筆數不足 30 筆，使用靜態 TAIWAN_FDA_FALLBACK（預設值）
#   - 若計算過程出錯，同樣使用靜態 Fallback
#   - Fallback Profile 的 computed_at=None，可透過 is_fallback 屬性識別

logger = logging.getLogger(__name__)


class NormalizationService:

    MINIMUM_SAMPLE_SIZE = 30 # 最小樣本數，低於此值使用靜態 Fallback

    def __init__(self, scoring_model: IScoringModel) -> None:
        self._model: IScoringModel = scoring_model
        self._profile: Optional[NormalizationProfile] = None

    def build_and_cache(
        self,
        food_repo: IFoodRepository,
        source_tag: str = "taiwan_fda",
        min_sample: Optional[int] = None,
    ) -> NormalizationProfile:
        # 計算並快取 NormalizationProfile
        # 此方法在應用程式啟動時由 Container.initialize 呼叫        
        threshold = min_sample or self.MINIMUM_SAMPLE_SIZE

        try:
            raw_scores = self._compute_raw_scores(food_repo)

            if len(raw_scores) < threshold:
                logger.warning(
                    "[NormalizationService] 資料筆數不足 %d 筆（實際 %d 筆），使用靜態 fallback。",
                    threshold, len(raw_scores),
                )
                self._profile = TAIWAN_FDA_FALLBACK
                return TAIWAN_FDA_FALLBACK

            profile = self._build_stats(raw_scores, source_tag)
            self._profile = profile
            logger.info("[NormalizationService] Profile 建立完成：%s", profile.summary())
            return profile

        except Exception as exc:
            logger.error(
                "[NormalizationService] 計算失敗，使用靜態 fallback。錯誤：%s",
                exc, exc_info=True,
            )
            self._profile = TAIWAN_FDA_FALLBACK
            return TAIWAN_FDA_FALLBACK

    def get_current_profile(self) -> NormalizationProfile:
        if self._profile is None:
            logger.warning("[NormalizationService] Profile 尚未初始化，使用靜態 fallback。")
            return TAIWAN_FDA_FALLBACK
        return self._profile

    def is_profile_stale(self, days: int = 30) -> bool:        
        if self._profile is None:
            return True
        return self._profile.is_stale(days=days)

    def reset(self) -> None:
        self._profile = None


    def _compute_raw_scores(self, food_repo: IFoodRepository) -> List[float]:
        food_entities = food_repo.get_all()
        raw_scores: List[float] = []

        for food in food_entities:
            score = self._score_one(food)
            if score is not None:
                raw_scores.append(score)

        logger.debug(
            "[NormalizationService] 成功計算 %d / %d 筆原始分數",
            len(raw_scores), len(food_entities),
        )
        return raw_scores

    def _score_one(self, food_entity) -> Optional[float]:
        try:
            engine_input: EngineFoodInput = EngineInputMapper.from_entity(food_entity)
        except Exception as exc:
            logger.debug(
                "[NormalizationService] DTO 建立失敗 (%s): %s",
                food_entity.integration_code, exc,
            )
            return None

        if engine_input.calories <= 0:
            return None

        try:
            breakdown = self._model.calculate_score(
                engine_input, category="", population=""
            )
            return breakdown.raw_score
        except Exception as exc:
            logger.debug(
                "[NormalizationService] 單筆計算失敗 (%s): %s",
                food_entity.integration_code, exc,
            )
            return None

    @staticmethod
    def _build_stats(raw_scores: List[float], source_tag: str) -> NormalizationProfile:
        """從原始分數列表建立統計 profile。"""
        sorted_scores = sorted(raw_scores)
        n = len(sorted_scores)

        def percentile(p: float) -> float:
            idx = max(0, min(n - 1, int(n * p)))
            return sorted_scores[idx]

        mean = statistics.mean(sorted_scores)
        stdev = statistics.stdev(sorted_scores) if n > 1 else 1.0
        p50 = percentile(0.50)
        skew = (mean - p50) / stdev if stdev > 0 else 0.0
        now = datetime.now(tz=timezone.utc)

        return NormalizationProfile(
            p5=percentile(0.05),
            p50=p50,
            p95=percentile(0.95),
            mean=mean,
            stdev=stdev,
            skew=round(skew, 4),
            n=n,
            source_tag=source_tag,
            version=f"{now.year}.{now.month:02d}.1",
            computed_at=now,
        )
