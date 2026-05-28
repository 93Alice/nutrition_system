import logging
from contextlib import asynccontextmanager
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.bootstrap.container import Container
from app.infrastructure.database.session import init_db, SessionLocal

# FastAPI 應用程式入口

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # FastAPI 生命週期管理
    # yield 前：啟動初始化（初始化 DB、建立評分引擎、計算標準化 Profile）
    # yield 後：關閉清理（清除 app.state 中的單例）    
    init_db()  # 若資料表不存在，自動建立（SQLAlchemy 的 create_all）
    db = SessionLocal()
    try:
        Container.initialize(app, db, source_tag="taiwan_fda_v5")
    except Exception as exc:
        logger.error("[Startup] Container 初始化失敗：%s", exc, exc_info=True)
    finally:
        db.close()

    yield

    Container.teardown(app)


app = FastAPI(
    title="Nutrition Analysis System",
    description=(
        "台灣食品營養分析系統 v5.2\n"
        "模組化 NRF 評分引擎，結合 NOVA 加工分級與"
        "升糖負荷估算、蛋白質品質評估與營養概覽視覺化。\n"
        "v5.1：新增 Top N 食品排行榜。\n"
        "v5.2：新增 AI 營養助手（意圖解析 + 個人化食品推薦 + 自然語言回覆）。"
    ),
    version="5.2",
    lifespan=lifespan,
)

# CORS 設定：僅允許前端開發伺服器（http://localhost:5173）
# 正式部署時需修改為實際前端網域

# 路由掛載（6 個模組）：
#   /recommendation/{code}         → 單一食品分析
#   /foods/search                  → 食品搜尋
#   /foods/top                     → 排行榜
#   /recommendation/{code}/nutrilens → 營養概覽 視覺化
#   /assistant/chat                → AI 助手
#   /api/contract                  → 前後端合約

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from app.api.nutrition import recommendation      
from app.api.nutrition import food_search        
from app.api.nutrition import contract_endpoint   
from app.api.nutrition import nutrilens_endpoint 
from app.api.nutrition import top_foods_endpoint  
from app.api.nutrition import assistant_endpoint  

app.include_router(recommendation.router)
app.include_router(food_search.router)
app.include_router(contract_endpoint.router)
app.include_router(nutrilens_endpoint.router)
app.include_router(top_foods_endpoint.router)
app.include_router(assistant_endpoint.router)


@app.get("/")
def health_check() -> dict:
    # 健康檢查端點：回傳系統狀態
    # 包含：版本、NormalizationProfile 狀態、AI 功能是否啟用   
    import os

    norm_svc = getattr(app.state, "normalization_service", None)
    profile_summary = (
        norm_svc.get_current_profile().summary() if norm_svc else "未初始化"
    )
    profile_stale = norm_svc.is_profile_stale(days=30) if norm_svc else True

    return {
        "status":        "healthy",
        "version":       "5.2",
        "scoring_model": "NRFModel (modular, NOVA classification, GL estimation)",
        "norm_profile":  profile_summary,
        "profile_stale": profile_stale,
        "ai_assistant":  bool(os.getenv("GEMINI_API_KEY")),
        "features": [
            "non_linear_threshold_penalty",
            "nova_classification",
            "glycemic_load",
            "protein_quality_pdcaas",
            "satiety_index",
            "nutrient_synergy_antagonism",
            "diminishing_returns",
            "fastapi_native_di",
            "split_interpreters",
            "unified_engine_input_mapper",
            "highlights_semantic_mapping",
            "food_search_autocomplete_api",
            "single_source_of_truth_contract_v4",
            "nutrilens_traffic_light",
            "nutrilens_balance_bars",
            "nutrilens_gauge_rings",
            "top_n_foods_ranking",
            "ai_nutrition_assistant",
        ],
    }

if __name__ == "__main__":
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)