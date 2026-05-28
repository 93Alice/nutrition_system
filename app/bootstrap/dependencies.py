from typing import Generator
from fastapi import Depends, Request
from sqlalchemy.orm import Session
from app.infrastructure.database.session import SessionLocal
from app.infrastructure.repositories.food_repository import FoodRepository
from app.application.services.nutrition_service import NutritionService
from app.application.services.food_ingestion_service import FoodIngestionService
from app.application.services.top_foods_service import TopFoodsService
from app.application.orchestrators.recommendation_orchestrator import RecommendationOrchestrator
from app.application.factories.engine_input_factory import EngineInputFactory
from app.application.interpreters.aggregate_interpreter import AggregateInterpreter
from app.engines.policy.allergen_policy import AllergenPolicy
from app.engines.scoring_engine import ScoringEngine
from app.engines.configs.normalization_profile import NormalizationProfile
from app.application.services.normalization_service import NormalizationService

# FastAPI 依賴注入工廠
# 每個請求都會透過這些函式建立當次請求所需的服務實例
# 設計模式：Dependency Injection（依賴注入），避免全域可變狀態

def get_db() -> Generator[Session, None, None]:
    # 資料庫 Session 工廠（Request 範圍）
    # 每個 HTTP 請求建立一個新的 Session，請求結束後自動關閉
    # 使用 yield 確保即使發生異常也能正確關閉連線    
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_scoring_engine(request: Request) -> ScoringEngine:
    # 從 app.state 取出全域 ScoringEngine（應用程式啟動時建立的單例）    
    return request.app.state.scoring_engine


def get_normalization_service(request: Request) -> NormalizationService:
    return request.app.state.normalization_service


def get_current_profile(
    norm_svc: NormalizationService = Depends(get_normalization_service),
) -> NormalizationProfile: 
    return norm_svc.get_current_profile()



def get_food_repository(
    db: Session = Depends(get_db),
) -> FoodRepository:
    return FoodRepository(db)



def get_recommendation_orchestrator(
    scoring_engine: ScoringEngine = Depends(get_scoring_engine),
    profile: NormalizationProfile = Depends(get_current_profile),
) -> RecommendationOrchestrator:
    # 每次請求建立新的 Orchestrator 實例
    # 注入：ScoringEngine（全域）、NormalizationProfile（全域）
    # Orchestrator 本身無狀態，每次建立成本很低    
    return RecommendationOrchestrator(
        scoring_engine=scoring_engine,
        input_factory=EngineInputFactory(),
        interpreter=AggregateInterpreter(),
        allergen_policy=AllergenPolicy(),
        get_profile=lambda: profile,
    )


def get_nutrition_service(
    food_repo: FoodRepository = Depends(get_food_repository),
    orchestrator: RecommendationOrchestrator = Depends(get_recommendation_orchestrator),
) -> NutritionService:
    return NutritionService(food_repo, orchestrator)


def get_top_foods_service(
    food_repo:      FoodRepository       = Depends(get_food_repository),
    scoring_engine: ScoringEngine        = Depends(get_scoring_engine),
    profile:        NormalizationProfile = Depends(get_current_profile),
) -> TopFoodsService:
    return TopFoodsService(
        food_repo=food_repo,
        scoring_engine=scoring_engine,
        get_profile=lambda: profile,
    )


def get_assistant_service(
    food_repo:      FoodRepository       = Depends(get_food_repository),
    scoring_engine: ScoringEngine        = Depends(get_scoring_engine),
    profile:        NormalizationProfile = Depends(get_current_profile),
) -> "AssistantService":
    # AI 助手服務工廠
    # 注意：GEMINI_API_KEY 從環境變數讀取，未設定時 AI 功能自動停用
    #   → IntentParser 回傳空意圖（使用預設推薦邏輯）
    #   → ReplyGenerator 回傳固定提示訊息    
    pass
    from app.application.assistant.assistant_service import AssistantService

    top_foods_svc = TopFoodsService(
        food_repo=food_repo,
        scoring_engine=scoring_engine,
        get_profile=lambda: profile,
    )
    return AssistantService(top_foods_service=top_foods_svc)


def get_ingestion_service(
    db: Session = Depends(get_db),
    request: Request = None,
) -> FoodIngestionService:
    from app.infrastructure.crawler.fda_crawler import FDACrawler
    from app.infrastructure.crawler.excel_parser import FDAExcelParser

    return FoodIngestionService(
        food_repo=FoodRepository(db),
        crawler=FDACrawler(excel_parser=FDAExcelParser()),
    )