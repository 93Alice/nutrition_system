"""
營養概覽 應用層資料傳輸物件（Data Transfer Objects）。

職責說明：
    定義 NutriLensService 與上層（Assembler / Endpoint）之間傳遞資料的
    純 Python 資料結構，不含任何業務邏輯或資料庫依賴。

資料流向：
    NutriLensService.compute()
        → NutriLensResult（此檔案定義）
        → NutriLensAssembler.assemble()
        → NutriLensSchema（Pydantic，序列化為 JSON 回應）
        → 前端 NutriLensTab → NutriLensCardGrid

設計原則：
    - 使用 @dataclass(frozen=True) 確保物件不可變（immutable），
      防止在傳遞過程中被意外修改，提高資料一致性。
    - DTO 不包含任何商業規則判斷，僅作為資料容器（Data Container）。
    - 所有數值皆以每 100g 可食部為基準，與 FDA 原始資料單位一致。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass(frozen=True)
class NutriLensItem:
    """
    單一營養素的 營養概覽 視覺化資料項目。

    每個 NutriLensItem 對應前端一張「交通燈號卡片（NutriLensCard）」，
    包含計算好的燈號、百分比、顯示數值，以及 tooltip 說明文字。

    交通燈號語意（light 欄位）：
        GREEN（綠）→ 益處指標：含量充足 / 限制指標：含量安全低
        AMBER（黃）→ 益處指標：部分來源 / 限制指標：需適量注意
        RED  （紅）→ 益處指標：含量不足 / 限制指標：含量偏高須限制

    燈號判斷標準（以鈉為例，is_limit=True）：
        pct < 10% MRV  → GREEN（低鈉，安全）
        pct < 30% MRV  → AMBER（中鈉，適量）
        pct ≥ 30% MRV  → RED  （高鈉，需限制）

    燈號判斷標準（以蛋白質為例，is_limit=False）：
        pct ≥ 15% DV → GREEN（良好來源）
        pct ≥  5% DV → AMBER（部分來源）
        pct <  5% DV → RED  （含量不足）

    參考：FDA 食品標示「良好來源（Good Source）」定義 ≥ 10–15% DV；
          WHO sodium guideline 2023（< 2000mg/day）。

    Attributes:
        key:           系統內部鍵名，與 EngineFoodInput 的欄位名一致，
                       例如 "protein"、"sodium"、"calories"。
        name_zh:       中文顯示名稱，例如「蛋白質」「鈉」「熱量」。
        light:         交通燈號語意值，對應 contract.TrafficLight 常數
                       （GREEN / AMBER / RED）。
        is_limit:      True 表示「限制指標（越低越好）」（如鈉、糖、飽和脂肪）；
                       False 表示「益處指標（越高越好）」（如蛋白質、纖維、鈣）。
        display_value: 已格式化的顯示字串，含數值與單位，例如「31.0g」「320mg」。
        dv_pct:        佔每日建議量（DV）或每日上限（MRV）的百分比（可超過 100%）。
                       前端用此值繪製環形進度圖（clamped 至 100 再計算弧長）。
        ref_value:     參考基準值（DV 或 MRV），例如蛋白質 DV = 50g、鈉 MRV = 2000mg。
        unit:          數值單位，例如 "g"、"mg"、"kcal"。
        tooltip_zh:    中文說明文字，顯示燈號判斷標準與參考來源，
                       在前端 NutriLensCard hover 時顯示。
    """

    key:           str
    name_zh:       str
    light:         str    # 對應 app/api/contract.py TrafficLight 常數
    is_limit:      bool   # True = 限制指標（鈉/糖/飽和脂肪）；False = 益處指標（蛋白質/纖維/鈣）
    display_value: str    # 已格式化字串，如 "31.0g"、"320mg"、"165kcal"
    dv_pct:        float  # 佔 DV 或 MRV 的百分比（%），可能超過 100（超標時前端顯示閃爍動畫）
    ref_value:     float  # 參考基準值（DV 或 MRV），單位與 unit 一致
    unit:          str    # 數值單位
    tooltip_zh:    str    # 燈號判斷標準說明，前端 hover 時顯示


@dataclass(frozen=True)
class NutriLensResult:
    """
    NutriLensService.compute() 的完整計算結果，作為應用層輸出的資料容器。

    此物件包含單一食品的所有 營養概覽 視覺化所需資料，
    由 NutriLensAssembler 轉換為 NutriLensSchema 後序列化回傳給前端。

    Attributes:
        integration_code: FDA 整合編號，例如 "f0_30"（大麥仁）。
        sample_name_zh:   食品中文名稱。
        category_name:    食品分類（可為 None，例如資料缺漏的食品）。
        calories:         每 100g 熱量（kcal），用於前端份量提示計算。
        serving_note:     份量換算提示文字（可為 None）。
                          針對典型攝取量非 100g 的類別自動生成，
                          例如堅果（30g/份）、牛奶（240ml/份）。
        items:            各營養素的 NutriLensItem 清單，
                          按固定順序排列（熱量、蛋白質、纖維、鈉、糖、飽和脂肪、鈣）。
    """

    integration_code: str
    sample_name_zh:   str
    category_name:    Optional[str]
    calories:         float                             # kcal/100g，用於份量換算提示
    serving_note:     Optional[str]                     # 份量換算提示，例如「典型一份 30g（1/3 杯）」
    items:            List[NutriLensItem] = field(default_factory=list)