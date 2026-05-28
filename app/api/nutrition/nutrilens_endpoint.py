# app/api/nutrition/nutrilens_endpoint.py

"""
營養概覽 視覺化 API 端點。

提供的 API：
    GET /recommendation/{fda_code}/nutrilens

功能說明：
    對單一食品計算「交通燈號（Traffic Light）」視覺化資料，
    回傳前端「營養概覽」Tab 所需的 JSON 資料。

    此端點與主要推薦端點（GET /recommendation/{fda_code}）平行，
    採用獨立呼叫設計而非整合在主回應中，原因如下：
        1. 「營養概覽」Tab 只在使用者切換至該 Tab 時才載入（Lazy Loading），
           避免每次查詢食品都計算不必要的資料，提升主端點回應速度。
        2. 營養概覽 計算邏輯與評分邏輯完全獨立，分離關注點（Separation of Concerns）。
        3. 族群（population）參數對 營養概覽 的影響（DV/MRV 調整）
           與主評分的族群影響（評分權重調整）是不同面向，
           需要獨立的族群化參數傳遞路徑。

URL 設計：
    /recommendation/{fda_code}/nutrilens
    採用巢狀路由設計，語意上表示「某食品（{fda_code}）的 營養概覽 視覺化」，
    與 /recommendation/{fda_code}（完整分析）形成清晰的層次關係。

{fda_code} 解析：
    此參數支援兩種格式：
        a. 標準 FDA 整合編號：直接使用，例如 "f0_30"（大麥仁）
        b. 食品名稱關鍵字：由 resolve_food_code() 搜尋 FoodRepository 取第一筆結果
    解析邏輯封裝於 food_lookup.resolve_food_code()，避免重複程式碼。

族群化（population）：
    透過 Query Parameter "population" 傳遞族群名稱，例如 "孕婦"、"糖尿病"。
    NutriLensService 使用族群專屬的 DV/MRV 計算百分比，
    確保不同族群看到符合其需求的燈號判斷。
    空字串代表一般成人（使用 NutritionReference 預設值）。

依賴注入：
    food_repo 透過 FastAPI Depends 機制注入，每次請求建立新的 Session 範圍實例，
    符合 Request-scoped 依賴的最佳實踐。
    NutriLensService 為純靜態方法（無狀態），直接呼叫無需注入。
"""

from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.nutrition.food_lookup import resolve_food_code
from app.api.schemas.nutrilens_schema import NutriLensSchema
from app.application.services.nutrilens_service import NutriLensService
from app.bootstrap.dependencies import get_food_repository
from app.infrastructure.repositories.food_repository import FoodRepository
from app.presentation.assemblers.nutrilens_assembler import NutriLensAssembler


# 路由器：前綴 /recommendation，與主要推薦端點共用路由前綴
# tags=["recommendation"] 使 Swagger UI 將此端點歸類在 recommendation 分組中
router = APIRouter(prefix="/recommendation", tags=["recommendation"])


@router.get("/{fda_code}/nutrilens", response_model=NutriLensSchema)
def get_nutrilens(
    fda_code:   str,
    population: str            = Query(default="", description="族群名稱（空 = 一般成人）"),
    food_repo:  FoodRepository = Depends(get_food_repository),
) -> NutriLensSchema:
    """
    取得單一食品的 營養概覽 交通燈號視覺化資料。

    處理流程：
        1. 解析 {fda_code}：若為名稱關鍵字則搜尋轉換為整合編號；
           若找不到對應食品則自動回傳 HTTP 404。
        2. 從 FoodRepository 取得完整食品實體（含所有營養素資料）；
           若整合編號不存在於資料庫則回傳 HTTP 404。
        3. 呼叫 NutriLensService.compute() 計算所有交通燈號與百分比。
        4. 透過 NutriLensAssembler 將 NutriLensResult（DTO）
           轉換為 NutriLensSchema（Pydantic）並序列化回傳。

    Args:
        fda_code:   路徑參數，FDA 整合編號（如 "f0_30"）或食品名稱關鍵字（如 "大麥仁"）
        population: 查詢參數，族群名稱（空字串 = 一般成人）
        food_repo:  FoodRepository 實例，由 FastAPI 依賴注入系統自動建立

    Returns:
        NutriLensSchema：包含交通燈號卡片清單的 JSON 回應

    Raises:
        HTTP 404：食品編號不存在或名稱關鍵字找不到對應食品
    """
    # 步驟 1：解析輸入值 → 取得標準 FDA 整合編號
    # resolve_food_code 若為名稱關鍵字則查資料庫取第一筆；
    # 若找不到則直接拋出 HTTPException(404)（不需要再額外判斷）
    resolved_code = resolve_food_code(fda_code, food_repo)

    # 步驟 2：從資料庫取得完整食品實體（含所有營養素）
    food_entity = food_repo.get_by_code(resolved_code)
    if not food_entity:
        # resolved_code 已通過 resolve_food_code 驗證，此處 404 代表資料庫記錄遺失
        raise HTTPException(status_code=404, detail="Food item not found")

    # 步驟 3：計算 營養概覽 資料（交通燈號、百分比、份量提示）
    result = NutriLensService.compute(
        food_entity=food_entity,
        population=population,
    )

    # 步驟 4：將 DTO 轉換為 Pydantic Schema 並回傳（FastAPI 自動序列化為 JSON）
    return NutriLensAssembler.assemble(result)