from fastapi import APIRouter, Depends, HTTPException

from app.api.nutrition.food_lookup import resolve_food_code
from app.api.schemas.recommendation_schema import RecommendationSchema
from app.application.services.nutrition_service import NutritionService
from app.infrastructure.repositories.food_repository import FoodRepository
from app.presentation.assemblers.recommendation_assembler import RecommendationAssembler
from app.bootstrap.dependencies import get_nutrition_service, get_food_repository

# 食品推薦分析端點
# GET /recommendation/{fda_code}
# 功能：對單一食品進行完整的營養分析，回傳評分、警示、說明、貢獻分解等
#
# {fda_code} 格式：
#   - 標準 FDA 整合編號："f0_30"（大麥仁）
#   - 食品名稱關鍵字："大麥仁"（透過 resolve_food_code 轉換為編號）
#
# 回應格式（RecommendationSchema）：
#   integration_code → FDA 整合編號
#   sample_name_zh   → 食品中文名稱
#   score            → ScoreSchema（raw_value: 0-100, grade: EXCELLENT/GOOD/FAIR/POOR）
#   badges           → 徽章清單（NOVA 等級、升糖負荷、蛋白質品質）
#   highlights       → 關鍵數值快覽（熱量、蛋白質、膳食纖維、鈉）
#   warnings         → 警示清單（過敏原、反式脂肪、超加工等）
#   explanations     → 自然語言說明段落
#   contributions    → 評分貢獻分解（正向 + 負向）
#   core_nutrients   → 完整營養素清單（來自 FDA 資料庫原始資料）

router = APIRouter(prefix="/recommendation", tags=["recommendation"])


@router.get("/{fda_code}", response_model=RecommendationSchema)
def get_recommendation(
    fda_code:  str,
    service:   NutritionService = Depends(get_nutrition_service),
    food_repo: FoodRepository   = Depends(get_food_repository),
) -> RecommendationSchema:
    resolved_code = resolve_food_code(fda_code, food_repo)

    try:
        result = service.get_recommendation_by_code(resolved_code)
    except ValueError:
        raise HTTPException(status_code=404, detail="Food item not found")

    return RecommendationAssembler.assemble(result)