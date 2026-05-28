"""
營養概覽 展示層組裝器（Assembler）。

職責說明：
    將應用層的 NutriLensResult（純 Python dataclass，DTO）
    轉換為 Pydantic Schema（NutriLensSchema），以便 FastAPI 序列化為 JSON 回應。

設計模式：
    Assembler 模式（展示層組裝器）
    與 Mapper 的差異：
        - Mapper：通常為雙向轉換（DTO ↔ ORM / Domain）
        - Assembler：通常為單向轉換（Domain/DTO → API Schema），
                     專注於「組裝」展示層所需的資料結構

為何需要 Assembler：
    1. 分離關注點（Separation of Concerns）：
       NutriLensService 只負責業務計算，不需要知道 Pydantic 或 API 格式。
    2. 型別安全：DTO（frozen dataclass）到 Pydantic Model 的明確轉換，
       避免型別錯誤在序列化時才被發現。
    3. 未來擴展性：若 API Schema 需要新增欄位（如 display_rank、color_hex），
       只需修改 Assembler，不影響業務邏輯層。

資料流向：
    NutriLensService.compute()
        → NutriLensResult（DTO）
        → NutriLensAssembler.assemble()（此檔案）
        → NutriLensSchema（Pydantic）
        → FastAPI 序列化為 JSON
        → 前端 getNutriLens() → toNutriLensViewModel() → NutriLensCardGrid
"""

from app.application.dtos.nutrilens_result import NutriLensResult
from app.api.schemas.nutrilens_schema import (
    NutriLensItemSchema,
    NutriLensSchema,
)


class NutriLensAssembler:
    """
    營養概覽 組裝器（純靜態方法，無狀態）。

    設計為靜態方法類別，不需要實例化，與 NutriLensService 的設計風格一致。
    """

    @classmethod
    def assemble(cls, result: NutriLensResult) -> NutriLensSchema:
        """
        將 NutriLensResult（DTO）組裝為 NutriLensSchema（Pydantic Model）。

        轉換邏輯：
            - NutriLensResult 的頂層欄位逐一對應到 NutriLensSchema 的欄位
            - NutriLensResult.items（List[NutriLensItem]）
              → NutriLensSchema.items（List[NutriLensItemSchema]）
              透過列表推導式逐項轉換，欄位一一對應（名稱完全相同）

        NutriLensSchema 會自動附加 contract_version（來自 CONTRACT_VERSION 常數），
        前端每次收到回應時會驗證此版本號，版本不符時拋出 ContractVersionError。

        Args:
            result: NutriLensService.compute() 回傳的計算結果 DTO

        Returns:
            NutriLensSchema：包含完整交通燈號資料的 Pydantic Schema，
                             可直接由 FastAPI 序列化為 JSON 回傳給前端
        """
        return NutriLensSchema(
            # 食品識別資訊（直接從 DTO 複製）
            integration_code=result.integration_code,
            sample_name_zh=result.sample_name_zh,
            category_name=result.category_name,

            # 熱量（供前端計算份量換算提示的分子）
            calories=result.calories,

            # 份量換算提示文字（可為 None，前端 ServingNote 元件條件渲染）
            serving_note=result.serving_note,

            # 交通燈號卡片清單（NutriLensItem → NutriLensItemSchema）
            # 欄位一一對應，無需額外轉換邏輯
            items=[
                NutriLensItemSchema(
                    key=item.key,                     # 系統鍵名，例如 "protein"
                    name_zh=item.name_zh,             # 中文名稱，例如「蛋白質」
                    light=item.light,                 # 燈號：GREEN / AMBER / RED
                    is_limit=item.is_limit,           # True = 限制指標；False = 益處指標
                    display_value=item.display_value, # 格式化數值，例如 "31.0g"
                    dv_pct=item.dv_pct,               # 佔 DV/MRV 百分比，前端用於環形圖
                    ref_value=item.ref_value,         # 參考基準值（DV 或 MRV）
                    unit=item.unit,                   # 單位，例如 "g"、"mg"
                    tooltip_zh=item.tooltip_zh,       # hover 說明文字
                )
                for item in result.items
            ],
            # contract_version 欄位由 NutriLensSchema 的 Pydantic Field default
            # 自動填入 CONTRACT_VERSION，此處不需要手動傳遞
        )