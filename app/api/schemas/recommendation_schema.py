"""
單一食品推薦分析的 Pydantic 請求／回應 Schema（API Contract v4）。
 
資料流向：
    GET /recommendation/{fda_code}
        → RecommendationOrchestrator（評分、分析、說明生成）
        → RecommendationAssembler.assemble()（DTO → Schema 轉換）
        → RecommendationSchema（序列化回應）
        → 前端 ResultContainer → 各 Tab 元件
 
版本保護：
    RecommendationSchema.contract_version 固定為 CONTRACT_VERSION（目前為 "4"）。
    前端 contractLoader.js 啟動時會驗證版本是否相符，
    不一致時拋出 ContractVersionError，避免前後端靜默不相容。
 
注意：
    所有含 semantic_value 的欄位（如 BadgeSchema.semantic_value、
    WarningSchema.level）均使用 app/api/contract.py 中定義的合約常數，
    前端透過 /api/contract 端點取得這些常數並進行比對，
    不應在前後端分別硬編碼字串。
"""

from __future__ import annotations
from typing import List, Literal, Optional
from pydantic import BaseModel, Field
from app.api.contract import CONTRACT_VERSION


# ──────────────────────────────────────────────────────────────────────────
# 評分相關 Schema
# ──────────────────────────────────────────────────────────────────────────

class ScoreSchema(BaseModel):
    """
    食品的綜合營養評分摘要。
 
    Attributes:
        raw_value:  標準化後的最終評分（0–100），
                    由 NormalizationProfile 百分位數映射計算。
                    供前端 ScoreRing SVG 圓弧進度圖計算 stroke-dashoffset。
        grade:      評分等級，對應 contract.ScoreGrade 常數
                    （EXCELLENT ≥ 80 / GOOD ≥ 60 / FAIR ≥ 40 / POOR < 40 / UNSAFE）。
        risk_level: 風險等級文字，對應 contract.RiskLevel 常數，
                    由 ScoringEngine._classify_risk() 依 final_score 判斷。
    """

    raw_value:  float = Field(..., ge=0, le=100, description="原始分數 0–100，供圓環弧長計算")
    grade:      str   = Field(..., description="ScoreGrade 常數：EXCELLENT | GOOD | FAIR | POOR | UNSAFE")
    risk_level: str   = Field(..., description="RiskLevel 常數：EXCELLENT | GOOD | FAIR | POOR | UNSAFE")

    model_config = {"from_attributes": True}


# ──────────────────────────────────────────────────────────────────────────
# 徽章相關 Schema
# ──────────────────────────────────────────────────────────────────────────
class BadgeSchema(BaseModel):
    """
    食品特性徽章，對應前端 Badge UI 元件。
 
    目前支援三種徽章類型：
        - "nova"          ：NOVA 加工程度（1–4 級），
                            semantic_value 對應 contract.ProcessingLevel。
        - "glycemic_load" ：升糖負荷（GL），
                            semantic_value 對應 contract.GlycemicLoadCategory（LOW / MEDIUM / HIGH）。
        - "protein_quality"：蛋白質品質評分（近似 PDCAAS），
                            semantic_value 對應 contract.ProteinQualityTier（HIGH / MEDIUM / LOW）。
 
    Attributes:
        type:           徽章類型識別碼（"nova" | "glycemic_load" | "protein_quality"）。
        semantic_value: 機器可讀的語意值，前端用於對應色彩 token，不直接顯示。
        display_code:   人類可讀的簡短標籤，直接顯示在 UI 上（如 "NOVA 4"、"GL 22.3"）。
        description:    詳細說明，用於前端 tooltip hover 顯示。
    """    
    type:           str = Field(..., description="nova | glycemic_load | protein_quality")
    semantic_value: str = Field(..., description="機器可讀語意值，如 ULTRA_PROCESSED / HIGH")
    display_code:   str = Field(..., description="人類可讀簡短標籤，如 NOVA 4 / GL 22.3")
    description:    str = Field(..., description="詳細說明，前端可用於 tooltip")

    model_config = {"from_attributes": True}


# ──────────────────────────────────────────────────────────────────────────
# 警示相關 Schema
# ──────────────────────────────────────────────────────────────────────────

class WarningSchema(BaseModel):
    """
    健康警示訊息，對應前端 AlertBanner UI 元件。
 
    警示來源（WarningBuilder）：
        - 反式脂肪 ≥ 30% MRV → level = HIGH,  warning_code = TRANS_FAT_DETECTED
        - NOVA 4 超加工食品   → level = MEDIUM, warning_code = ULTRA_PROCESSED
        - GL > 20 高升糖負荷  → level = MEDIUM, warning_code = HIGH_GLYCEMIC_LOAD
        - 鈉 ≥ 60% MRV        → level = HIGH,  warning_code = EXTREME_SODIUM
        - 過敏原偵測           → level = CRITICAL（由 AllergenPolicy 判斷）
 
    Attributes:
        level:        警示嚴重程度，對應 contract.WarningLevel（CRITICAL / HIGH / MEDIUM）。
                      前端依此決定 AlertBanner 背景色（danger / warning）。
        warning_code: 警示類型代碼，對應 contract.WarningCode 常數，
                      供前端程式化判斷（如決定是否顯示特定提示）。
        message:      人類可讀的警示說明文字，直接渲染到 UI。
    """

    level:        str = Field(..., description="WarningLevel 常數：CRITICAL | HIGH | MEDIUM")
    warning_code: str = Field(..., description="WarningCode 常數，如 ALLERGEN_DETECTED")
    message:      str = Field(..., description="人類可讀說明文字")

    model_config = {"from_attributes": True}


# ──────────────────────────────────────────────────────────────────────────
# 關鍵數值摘要 Schema
# ──────────────────────────────────────────────────────────────────────────

class NutrientHighlightSchema(BaseModel):
    """
    關鍵營養素快速瀏覽卡的資料（前端 NutrientCard / MetaCard 元件）。
 
    顯示順序依前端 HIGHLIGHT_ORDER 固定為：calories → protein → fiber → sodium。
 
    設計決策：
        此 Schema 只回傳純數值（numeric_value）與單位，
        不在後端進行格式化（如 "350 kcal"），
        由前端 formatHighlight() 負責拼接顯示字串，
        以維持 i18n 與格式調整的彈性。
 
    Attributes:
        key:           語意鍵名（"calories" | "protein" | "fiber" | "sodium"）。
        numeric_value: 純數值（可為 None，表示 FDA 資料缺漏）。
        unit:          數值單位（如 "kcal"、"g"、"mg"；可為 None）。
    """

    key:           str            = Field(..., description="calories | protein | fiber | sodium")
    numeric_value: Optional[float] = Field(None, description="純數值，前端負責格式化與單位拼接")
    unit:          Optional[str]  = Field(None)

    model_config = {"from_attributes": True}

 
 
# ──────────────────────────────────────────────────────────────────────────
# 評分貢獻分解 Schema
# ──────────────────────────────────────────────────────────────────────────

class ContributionSchema(BaseModel):
    """
    單一營養素對最終評分的貢獻分解（前端 WaterfallBar / BalanceScaleChart 元件）。
 
    正向貢獻（POSITIVE）對應加分項目，負向貢獻（NEGATIVE）對應扣分項目。
    score 始終為正數（絕對值），方向由 direction 欄位決定。
 
    排序規則（由 RecommendationOrchestrator._build_contributions 執行）：
        正向貢獻：依 score 降序（貢獻最大在前）
        負向貢獻：依 score 升序（扣分最重在前）
 
    Attributes:
        nutrient_key: 標準欄位鍵名（如 "protein"、"sodium"），
                      對應 NutrientTaxonomy.FDA_TO_STANDARD 的目標鍵。
        name_zh:      中文名稱，直接顯示在貢獻條形圖的標籤。
        score:        貢獻分數絕對值（≥ 0），供前端計算條形寬度比例。
        direction:    貢獻方向，對應 contract.ContributionDirection（POSITIVE | NEGATIVE）。
        description:  說明文字，前端條形圖的 tooltip 內容，格式為 "+12.3分：蛋白質..." 或 "-8.5分：鈉..."。
    """

    nutrient_key: str   = Field(..., description="標準欄位 key，如 protein / sodium")
    name_zh:      str   = Field(..., description="中文名稱")
    score:        float = Field(..., description="絕對值（≥ 0），供比例計算")
    direction:    str   = Field(..., description="ContributionDirection 常數：POSITIVE | NEGATIVE")
    description:  str   = Field(..., description="說明文字，前端可用於 tooltip")

    model_config = {"from_attributes": True}


# ──────────────────────────────────────────────────────────────────────────
# 營養素原始數值 Schema
# ──────────────────────────────────────────────────────────────────────────

class NutrientSchema(BaseModel):
    """
    食品的原始營養素數值，來自 FDA 資料庫，未經任何加工或換算。
 
    用於前端「營養素」Tab（NutrientTable 元件），
    讓使用者能查看與 FDA 公開資料完全一致的原始數值。
 
    Attributes:
        name:  FDA 原始營養素名稱（中文），如「粗蛋白」「維生素C」。
        value: 原始字串值，保留 FDA 格式（如「微量」「<0.1」「365」）。
        unit:  單位（如 "g"、"mg"、"kcal"；可為 None）。
    """    
    name:  str
    value: str
    unit:  Optional[str] = None

    model_config = {"from_attributes": True}


# ──────────────────────────────────────────────────────────────────────────
# 搜尋自動完成 Schema
# ──────────────────────────────────────────────────────────────────────────

class FoodSuggestionSchema(BaseModel):
    """
    食品搜尋自動完成的單筆建議項目（GET /foods/search 端點回應）。
 
    前端 SearchBar 使用 debounce 300ms 後呼叫此端點，
    在下拉選單中顯示建議項目。
    使用者點擊建議項目後，以 code（整合編號）發起正式查詢，
    而非以 name（顯示名稱）查詢，確保結果唯一。
 
    Attributes:
        code:     FDA 整合編號（如 "f0_30"），用於後續的 /recommendation/{code} 查詢。
        name:     食品中文名稱，顯示在下拉選單。
        category: 食品分類，顯示在建議項目右側。
    """

    code:     str = Field(..., description="食品整合編號，如 f0_30")
    name:     str = Field(..., description="中文名稱")
    category: str = Field(..., description="食品分類")

    model_config = {"from_attributes": True}


# ──────────────────────────────────────────────────────────────────────────
# 主回應 Schema
# ──────────────────────────────────────────────────────────────────────────

class RecommendationSchema(BaseModel):
    """
    GET /recommendation/{fda_code} 的完整回應體（API Contract v4）。
 
    前端 ResultContainer 接收此 Schema 後，呼叫各 ViewModel mapper
    將資料分發給五個 Tab 的展示元件：
        - 總覽 Tab      ← highlights + contributions（前幾項）
        - 評分分析 Tab  ← contributions（完整清單）
        - 營養概覽 Tab ← 另外呼叫 /nutrilens 端點
        - 營養素 Tab    ← core_nutrients
        - 詳細分析 Tab  ← explanations + analysis_notes
 
    Attributes:
        contract_version: API 合約版本（固定 "4"），前端啟動時驗證。
        integration_code: FDA 整合編號。
        sample_name_zh:   食品中文名稱。
        category_name:    食品分類（可為 None）。
        score:            評分摘要（ScoreSchema）。
        badges:           特性徽章清單（NOVA / GL / 蛋白質品質）。
        highlights:       關鍵數值快覽，固定順序：calories → protein → fiber → sodium。
        warnings:         健康警示清單（依嚴重程度排序）。
        explanations:     白話說明段落，由 NarrativeEngine 生成，第一段為 OpenerCard。
        analysis_notes:   技術備註，由各 Interpreter 生成，前端預設折疊顯示。
        contributions:    評分貢獻分解，正向降序 + 負向升序排列。
        core_nutrients:   FDA 原始營養素完整清單。
    """

    contract_version: Literal["3"] = Field(
        default=CONTRACT_VERSION,
        description="API contract 版本，前端應在此欄位做版本守衛",
    )

    integration_code: str           = Field(..., description="FDA 整合編號")
    sample_name_zh:   str           = Field(..., description="中文食品名稱")
    category_name:    Optional[str] = Field(None, description="食品分類")

    score: ScoreSchema = Field(..., description="評分摘要")

    badges:     List[BadgeSchema]             = Field(default_factory=list)
    highlights: List[NutrientHighlightSchema] = Field(
        default_factory=list,
        description="關鍵指標列表，順序為 calories / protein / fiber / sodium",
    )
    warnings: List[WarningSchema] = Field(default_factory=list)

    explanations:   List[str] = Field(default_factory=list, description="白話解釋")
    analysis_notes: List[str] = Field(default_factory=list, description="技術備註")

    contributions: List[ContributionSchema] = Field(
        default_factory=list,
        description="評分貢獻分解，已按正向降序 + 負向升序排列",
    )
    core_nutrients: List[NutrientSchema] = Field(
        default_factory=list,
        description="核心營養素表格資料",
    )

    model_config = {"from_attributes": True}