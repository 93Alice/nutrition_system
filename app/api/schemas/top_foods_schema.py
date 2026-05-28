"""
Top N 食品排行榜的 Pydantic 回應 Schema（GET /foods/top）。
 
資料流向：
    GET /foods/top?metric=protein&limit=10&exclude_dry=true
        → TopFoodsService.get_top_foods()（批次評分 + 排序）
        → top_foods_endpoint.py（組裝 Schema）
        → TopFoodsSchema（序列化回應）
        → 前端 toTopFoodsViewModel()（ViewModel 轉換）
        → TopFoodsPanel / ResultSection（UI 渲染）
 
設計決策：
    - RankingAuditSchema 提供完整的透明度資訊，讓使用者了解排行榜的計算依據，
      包含：原始資料筆數、各過濾步驟的排除原因與數量。
      此設計目的是增加使用者對排行榜的信任度。
    - TopFoodItemSchema 僅包含前端卡片顯示所需的欄位，
      詳細分析需點擊後再呼叫 /recommendation/{code} 端點取得。
    - 所有數值單位為每 100g 可食部。
"""

from __future__ import annotations
from typing import List, Optional
from pydantic import BaseModel, Field
from app.api.contract import CONTRACT_VERSION

class RankingAuditSchema(BaseModel):
    """
    排行榜資料品質審計資訊，提供排行計算過程的完整透明度。
 
    資料處理流程（各欄位對應的過濾步驟）：
        total_in_db
            └─ [DeduplicationGuard] 去除多年度 / 多月份重複取樣
               → after_dedup（排除 excluded_duplicate_count 筆）
                   └─ [CategoryExclusionGuard] 排除天然霸榜類別
                      → after_category_exclude（排除 excluded_category_names 中的類別）
                          └─ [SampleStateGuard] 過濾乾燥食品（若 exclude_dry=True）
                             → after_state_filter（排除 excluded_dry_count 筆）
                                 └─ [ScoringEngine] 批次評分
                                    → after_scoring（熱量 < 1 kcal 或計算失敗則排除）
 
    Attributes:
        total_in_db:              資料庫原始食品總筆數（目前約 2,213 筆）。
        after_dedup:              去重後剩餘筆數。
        after_category_exclude:   排除天然霸榜類別後的剩餘筆數。
        after_state_filter:       過濾乾燥食品後的剩餘筆數。
        after_scoring:            成功計算評分的食品筆數（即實際用於排行的總樣本數）。
        excluded_duplicate_count: 因多版本去重排除的筆數。
        excluded_category_names:  系統自動排除的類別名稱清單
                                  （依指標而異，如蛋白質排行排除「調味料及香辛料類」）。
        excluded_dry_count:       因乾燥 / 脫水狀態排除的筆數。
        dry_filter_applied:       本次排行是否套用了乾燥食品過濾（對應請求的 exclude_dry 參數）。
    """

    total_in_db:              int            = Field(..., description="資料庫原始食品總數")
    after_dedup:              int            = Field(..., description="去重後剩餘食品數")
    after_category_exclude:   int            = Field(..., description="排除天然霸榜類別後剩餘數")
    after_state_filter:       int            = Field(..., description="排除乾燥食品後剩餘數")
    after_scoring:            int            = Field(..., description="成功計算評分的食品數")
    excluded_duplicate_count: int            = Field(..., description="因多版本去重排除的筆數")
    excluded_category_names:  List[str]      = Field(default_factory=list, description="系統自動排除的類別名稱")
    excluded_dry_count:       int            = Field(..., description="因乾燥狀態排除的筆數")
    dry_filter_applied:       bool           = Field(..., description="是否套用了乾燥食品過濾")

    model_config = {"from_attributes": True}


class TopFoodItemSchema(BaseModel):
    """
    排行榜中單筆食品的摘要資訊，用於前端 PodiumCard / ListRow 元件。
 
    數值單位皆為每 100g 可食部，與 FDA 原始資料單位一致。
    grade 對應 contract.ScoreGrade 常數，前端依此決定卡片顏色。
 
    Attributes:
        rank:             排行名次（從 1 開始）。
        integration_code: FDA 整合編號，點擊卡片後用於查詢 /recommendation/{code}。
        sample_name_zh:   食品中文名稱。
        category_name:    食品分類（可為 None）。
        score:            標準化營養評分 0–100，小數點一位。
        grade:            評分等級，對應 contract.ScoreGrade 常數。
        calories:         熱量（kcal/100g）。
        protein:          蛋白質（g/100g）。
        fiber:            膳食纖維（g/100g）。
        sodium:           鈉（mg/100g）。
    """

    rank:             int           = Field(..., description="名次（1-indexed）")
    integration_code: str           = Field(..., description="FDA 整合編號")
    sample_name_zh:   str           = Field(..., description="中文食品名稱")
    category_name:    Optional[str] = Field(None, description="食品分類")
    score:            float         = Field(..., ge=0, le=100, description="最終營養評分 0–100")
    grade:            str           = Field(..., description="ScoreGrade 常數")
    calories:         float         = Field(..., description="每 100g 熱量（kcal）")
    protein:          float         = Field(..., description="每 100g 蛋白質（g）")
    fiber:            float         = Field(..., description="每 100g 膳食纖維（g）")
    sodium:           float         = Field(..., description="每 100g 鈉（mg）")

    model_config = {"from_attributes": True}


class TopFoodsSchema(BaseModel):
    """
    GET /foods/top 的完整回應體（API Contract v4）。
 
    前端 toTopFoodsViewModel() 接收此 Schema 後，
    將 audit 轉換為 AuditBar 元件的顯示資料，
    將 items 依名次渲染為 PodiumCard（前 3 名）與 ListRow（第 4 名之後）。
 
    Attributes:
        contract_version: API 合約版本（固定為 CONTRACT_VERSION）。
        metric:           本次排行使用的指標鍵名（如 "protein"、"low_sodium"）。
        metric_label:     指標的中文顯示名稱（如「蛋白質」、「低鈉」）。
        category_filter:  套用的食品分類篩選（None 表示全類別）。
        population:       計算評分時使用的族群設定（空字串 = 一般成人）。
        audit:            資料品質審計資訊（見 RankingAuditSchema）。
        items:            排行結果清單，依 metric 排序，筆數 ≤ 請求的 limit 參數。
    """

    contract_version: str                    = Field(
        default=CONTRACT_VERSION,
        description="API contract 版本",
    )
    metric:           str                    = Field(...,  description="排行依據指標 key")
    metric_label:     str                    = Field(...,  description="排行依據指標中文名稱")
    category_filter:  Optional[str]          = Field(None, description="套用的類別篩選")
    population:       str                    = Field(...,  description="族群名稱")
    audit:            RankingAuditSchema     = Field(...,  description="資料品質審計資訊")
    items:            List[TopFoodItemSchema] = Field(default_factory=list)

    model_config = {"from_attributes": True}