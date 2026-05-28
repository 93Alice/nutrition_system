from fastapi import APIRouter, Depends, Query

from app.api.schemas.top_foods_schema import (
    RankingAuditSchema,
    TopFoodItemSchema,
    TopFoodsSchema,
)
from app.application.services.top_foods_service import (
    TopFoodsService,
    _METRIC_REGISTRY,
    list_available_metrics,
    DEFAULT_METRIC,
)
from app.bootstrap.dependencies import get_top_foods_service

# Top N 食品排行榜端點
# GET /foods/top?metric={指標}&category={類別}&limit={n}&population={族群}&exclude_dry={bool}
# GET /foods/top/metrics（取得可用指標清單）
#
# 查詢參數說明：
#   metric      → 排行指標（score/protein/fiber/...），預設 score
#   category    → 食品類別篩選（空字串 = 不篩選）
#   limit       → 回傳筆數（1-100），預設 10
#   population  → 族群（影響評分計算）
#   exclude_dry → 是否排除乾燥食品（預設 true）
#
# 回應中的 audit 欄位提供透明度資訊，讓使用者了解排行的計算依據

router = APIRouter(prefix="/foods", tags=["foods"])


@router.get("/top", response_model=TopFoodsSchema)
def get_top_foods(
    metric:      str  = Query(
        DEFAULT_METRIC,
        description=(
            "排行指標：score / protein / fiber / calcium / iron / "
            "potassium / vitamin_c / vitamin_d / low_sodium / low_sugar / low_calories"
        ),
    ),
    category:    str  = Query("",    description="食品分類篩選（空 = 不篩選）"),
    limit:       int  = Query(10,    ge=1, le=100, description="回傳筆數上限"),
    population:  str  = Query("",    description="族群名稱（空 = 一般成人）"),
    exclude_dry: bool = Query(True,  description="是否排除乾燥食品（預設 True；乾/生不可比）"),
    service: TopFoodsService = Depends(get_top_foods_service),
) -> TopFoodsSchema:
    result = service.get_top_foods(
        metric=metric,
        category=category or None,
        limit=limit,
        population=population,
        exclude_dry=exclude_dry,
    )

    metric_label = _METRIC_REGISTRY.get(result.metric, _METRIC_REGISTRY[DEFAULT_METRIC]).label

    return TopFoodsSchema(
        metric=result.metric,
        metric_label=metric_label,
        category_filter=result.category_filter,
        population=result.population,
        audit=RankingAuditSchema(
            total_in_db=result.audit.total_in_db,
            after_dedup=result.audit.after_dedup,
            after_category_exclude=result.audit.after_category_exclude,
            after_state_filter=result.audit.after_state_filter,
            after_scoring=result.audit.after_scoring,
            excluded_duplicate_count=result.audit.excluded_duplicate_count,
            excluded_category_names=result.audit.excluded_category_names,
            excluded_dry_count=result.audit.excluded_dry_count,
            dry_filter_applied=result.audit.dry_filter_applied,
        ),
        items=[
            TopFoodItemSchema(
                rank=item.rank,
                integration_code=item.integration_code,
                sample_name_zh=item.sample_name_zh,
                category_name=item.category_name,
                score=item.score,
                grade=item.grade,
                calories=item.calories,
                protein=item.protein,
                fiber=item.fiber,
                sodium=item.sodium,
            )
            for item in result.items
        ],
    )


@router.get("/top/metrics", response_model=list[dict])
def get_available_metrics() -> list[dict]:
    return list_available_metrics()