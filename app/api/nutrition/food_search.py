from fastapi import APIRouter, Depends, Query

from app.api.schemas.recommendation_schema import FoodSuggestionSchema
from app.bootstrap.dependencies import get_food_repository
from app.infrastructure.repositories.food_repository import FoodRepository

# 食品搜尋端點（autocomplete 用）
# GET /foods/search?q={keyword}&limit={n}
# 功能：模糊搜尋食品名稱或編號，回傳簡短建議清單
# 搜尋範圍：sample_name_zh（中文名稱）、common_names（俗名）、integration_code（編號）
# 使用場景：前端搜尋框的即時建議（debounce 300ms 後觸發）

router = APIRouter(prefix="/foods", tags=["foods"])


@router.get("/search", response_model=list[FoodSuggestionSchema])
def search_foods(
    q:     str = Query("", description="搜尋關鍵字（名稱或編號）"),
    limit: int = Query(10, ge=1, le=50, description="回傳上限"),
    repo:  FoodRepository = Depends(get_food_repository),
) -> list[FoodSuggestionSchema]:
    items = repo.search_by_keyword(keyword=q, limit=limit)
    return [
        FoodSuggestionSchema(
            code=item.integration_code,
            name=item.sample_name_zh,
            category=item.category_name or "",
        )
        for item in items
    ]