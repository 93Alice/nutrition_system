import logging
from typing import Optional

from fastapi import FastAPI
from sqlalchemy.orm import Session

from app.engines.scoring_engine import ScoringEngine
from app.engines.scoring.extended_nrf_model import ExtendedNRFModel
from app.application.services.normalization_service import NormalizationService
from app.infrastructure.repositories.food_repository import FoodRepository

# 應用程式容器：管理全域單例的生命週期
# 在 FastAPI 的 lifespan 事件中初始化（啟動時）與清除（關閉時）

logger = logging.getLogger(__name__)


class Container:
    @classmethod
    def initialize(
        cls,
        app: FastAPI,
        db: Session,
        source_tag: str = "taiwan_fda",
    ) -> None:
        # 初始化流程（應用程式啟動時執行一次）：
        #
        # 1. 建立 ExtendedNRFModel（評分模型，無狀態，可重用）
        # 2. 建立 ScoringEngine（封裝模型與標準化邏輯）
        # 3. 建立 NormalizationService，計算並快取 NormalizationProfile
        # 4. 將 ScoringEngine 與 NormalizationService 掛載到 app.state
        #    （FastAPI 的 app.state 是請求間共享的全域空間）        
        model = ExtendedNRFModel()
        scoring_engine = ScoringEngine(model)
        app.state.scoring_engine = scoring_engine
        logger.info("[Container] ScoringEngine (ExtendedNRFModel) 初始化完成。")

        norm_svc = NormalizationService(scoring_model=model)
        food_repo = FoodRepository(db)
        norm_svc.build_and_cache(food_repo, source_tag=source_tag)
        app.state.normalization_service = norm_svc

        profile = norm_svc.get_current_profile()
        logger.info("[Container] NormalizationProfile 就緒：%s", profile.summary())

    @classmethod
    def refresh_normalization(
        cls,
        app: FastAPI,
        db: Session,
        source_tag: str = "taiwan_fda",
    ) -> None:
        norm_svc: Optional[NormalizationService] = getattr(
            app.state, "normalization_service", None
        )
        if norm_svc is None:
            logger.warning("[Container] NormalizationService 尚未初始化，跳過 refresh。")
            return

        food_repo = FoodRepository(db)
        norm_svc.build_and_cache(food_repo, source_tag=source_tag)
        profile = norm_svc.get_current_profile()
        logger.info("[Container] NormalizationProfile 更新完成：%s", profile.summary())

    @classmethod
    def teardown(cls, app: FastAPI) -> None:
        app.state.scoring_engine = None
        app.state.normalization_service = None
        logger.info("[Container] 全域單例已清除。")
