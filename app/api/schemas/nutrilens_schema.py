"""
營養概覽 API 回應 Schema（Pydantic 定義）。

職責說明：
    定義 GET /recommendation/{fda_code}/nutrilens 端點的 JSON 回應結構。
    Pydantic 負責自動驗證欄位型別並序列化為 JSON，確保前後端資料格式一致。

資料流向：
    NutriLensService.compute()
        → NutriLensResult（DTO，Python 資料類別）
        → NutriLensAssembler.assemble()
        → NutriLensSchema（此檔案，Pydantic Model）
        → FastAPI 序列化為 JSON 回應
        → 前端 getNutriLens() → toNutriLensViewModel() → NutriLensCardGrid

版本保護：
    NutriLensSchema.contract_version 固定為 CONTRACT_VERSION（目前為 "4"）。
    前端 assertContractVersion() 在每次收到回應時驗證此欄位，
    版本不符時拋出 ContractVersionError，防止前後端靜默不相容。

前端渲染對應：
    NutriLensItemSchema → NutriLensCard 元件（交通燈號卡片）
    NutriLensSchema     → NutriLensTab 元件（整個「營養概覽」Tab）
"""

from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel

from app.api.contract import CONTRACT_VERSION


class NutriLensItemSchema(BaseModel):
    """
    單一營養素的 營養概覽 卡片資料（對應前端 NutriLensCard 元件）。

    所有計算邏輯（燈號判斷、百分比計算）已在 NutriLensService 完成，
    此 Schema 僅負責序列化，不包含任何業務邏輯。

    Attributes:
        key:           系統內部鍵名，對應 EngineFoodInput 欄位，
                       例如 "protein"、"sodium"、"calories"。
                       前端用此鍵名進行分組（益處指標 vs 限制指標）。
        name_zh:       中文顯示名稱，直接顯示於卡片標題，例如「蛋白質」「鈉」。
        light:         交通燈號值，對應 contract.TrafficLight 常數：
                       "GREEN" / "AMBER" / "RED"。
                       前端 trafficLightToToken() 將此值映射為 CSS 色彩 token。
        is_limit:      True 表示限制指標（越低越好，如鈉、糖、飽和脂肪）；
                       False 表示益處指標（越高越好，如蛋白質、纖維、鈣）。
                       前端用此值分組卡片為「益處指標」和「限制指標」兩區塊。
        display_value: 已格式化的數值字串，含單位，例如「31.0g」「320mg」「165kcal」。
                       直接顯示於卡片中央數值區域，後端負責格式化以確保一致性。
        dv_pct:        佔每日建議量（DV）或每日上限（MRV）的百分比，
                       例如蛋白質 31g / DV 50g × 100 = 62.0（%）。
                       前端 NutriLensCard 用此值計算 SVG 環形圖的弧長
                       （stroke-dashoffset），超過 100% 時 clamp 至 100 再計算，
                       並以紅色閃爍動畫提示超標。
        ref_value:     參考基準值（DV 或 MRV 的絕對量），
                       例如蛋白質 DV = 50（g）、鈉 MRV = 2000（mg）。
                       顯示於卡片底部，讓使用者了解評估基準。
        unit:          數值單位，與 display_value 的單位一致，例如 "g"、"mg"、"kcal"。
        tooltip_zh:    詳細說明文字，hover 時顯示，說明燈號判斷標準及參考來源，
                       例如「鈉佔每日上限（MRV 2000mg）的百分比。< 10% MRV = 低鈉（綠）...」。
    """

    key:           str    # 系統鍵名，對應 EngineFoodInput 欄位名
    name_zh:       str    # 中文名稱，直接顯示於卡片
    light:         str    # TrafficLight 常數：GREEN / AMBER / RED
    is_limit:      bool   # True = 限制指標；False = 益處指標
    display_value: str    # 格式化數值字串，例如 "31.0g"
    dv_pct:        float  # 佔 DV/MRV 的百分比，前端用於環形圖計算
    ref_value:     float  # 參考基準值（DV 或 MRV）
    unit:          str    # 單位，例如 "g"、"mg"、"kcal"
    tooltip_zh:    str    # hover 說明文字，含判斷標準與參考來源


class NutriLensSchema(BaseModel):
    """
    GET /recommendation/{fda_code}/nutrilens 的完整 JSON 回應體。

    此 Schema 是前端「營養概覽」Tab（NutriLensTab）的資料來源，
    包含一筆食品的所有交通燈號卡片資料以及輔助顯示資訊。

    前端接收此 Schema 後，由 toNutriLensViewModel() 轉換為 ViewModel，
    再傳給 NutriLensCardGrid 依 is_limit 分為兩個區塊渲染。

    Attributes:
        contract_version: API 合約版本（固定為 CONTRACT_VERSION，目前 "4"）。
                          前端 assertContractVersion() 每次收到回應時驗證此欄位，
                          版本不符時拋出 ContractVersionError。
        integration_code: FDA 整合編號，例如 "f0_30"（大麥仁）。
        sample_name_zh:   食品中文名稱。
        category_name:    食品分類（可為 None）。
        calories:         每 100g 熱量（kcal），
                          用於前端 ServingNote 計算每份實際熱量。
        serving_note:     份量換算提示文字（可為 None）。
                          針對典型攝取量非 100g 的食品類別生成，
                          例如「此類食品典型一份為一份(30g)，每份熱量約 XXkcal」。
        items:            NutriLensItemSchema 清單，每個元素對應一張交通燈號卡片。
                          順序：熱量 → 蛋白質 → 纖維 → 鈉 → 糖 → 飽和脂肪 → 鈣。
    """

    # 合約版本，前端每次收到回應時驗證
    contract_version: str = CONTRACT_VERSION

    integration_code: str            # FDA 整合編號
    sample_name_zh:   str            # 食品中文名稱
    category_name:    Optional[str] = None  # 食品分類（可為 None）
    calories:         float          # 每 100g 熱量（kcal）
    serving_note:     Optional[str] = None  # 份量換算提示（可為 None）
    items:            List[NutriLensItemSchema] = []  # 交通燈號卡片清單