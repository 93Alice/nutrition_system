"""
營養概覽 視覺化計算服務。

職責說明：
    對單一食品計算「交通燈號（Traffic Light）」評級，
    產出前端「營養概覽」Tab 所需的所有視覺化資料。

核心概念：
    營養概覽 並非評分系統，而是「資訊透明化」工具：
    直接展示每種營養素佔每日建議量（DV）或每日上限（MRV）的比例，
    讓使用者直觀地了解「這份食品對我今天的營養額度有多少影響」。

    這與 ScoringEngine 的評分邏輯（複雜加權、非線性懲罰）完全獨立；
    營養概覽 只做簡單的百分比計算與三色燈號分類，無權重、無懲罰。

燈號計算規則：

    【益處指標（is_limit=False，越高越好）】
    燈號函式：_benefit_light(pct, green_threshold, red_threshold)
        GREEN（良好來源）： pct ≥ green_threshold（預設 15% DV）
        AMBER（部分來源）： pct ≥ red_threshold  （預設  5% DV）
        RED  （含量不足）： pct <  red_threshold

    【限制指標（is_limit=True，越低越好）】
    燈號函式：_limit_light(pct, amber_threshold, red_threshold)
        GREEN（安全低量）： pct < amber_threshold （預設 10% MRV）
        AMBER（適量注意）： pct < red_threshold    （預設 30% MRV）
        RED  （需限制）：   pct ≥ red_threshold

    判斷標準參考來源：
        - FDA "Good Source" 定義：每份 ≥ 10% DV（此服務用 15%，更嚴格）
          來源：FDA Food Labeling Guide, 2013
        - WHO 鈉建議：< 2000mg/day（MRV = 2000mg）
          來源：WHO Guideline: Sodium intake for adults and children, 2023
        - WHO 遊離糖建議：< 50g/day（總熱量 < 10%）
          來源：WHO Guideline: Sugars intake for adults and children, 2015
        - AHA 飽和脂肪建議：< 7% 總熱量 ≈ < 20g/day
          來源：Sacks FM et al. Circulation 2017; AHA Dietary Guidelines

資料流向：
    FoodEntity（領域實體）
        → EngineInputMapper.from_entity()（轉換為 EngineFoodInput）
        → NutriLensService.compute()（計算燈號與百分比）
        → NutriLensResult（DTO）
        → NutriLensAssembler.assemble()
        → NutriLensSchema（Pydantic，序列化為 JSON）
        → 前端 NutriLensTab → NutriLensCardGrid

族群化支援：
    透過 PopulationProfile.resolve(population) 取得族群專屬的 DV/MRV，
    例如孕婦葉酸 DV = 600mcg（一般成人 400mcg），
    確保不同族群看到的百分比與燈號符合其實際需求。
"""

from __future__ import annotations

import logging
from typing import Dict, List, Optional, Tuple

from app.api.contract import TrafficLight
from app.application.dtos.nutrilens_result import (
    NutriLensItem,
    NutriLensResult,
)
from app.application.factories.engine_input_mapper import EngineInputMapper
from app.domain.entities.food import FoodEntity
from app.engines.configs.nutrition_reference import NutritionReference
from app.engines.configs.population_profile import PopulationProfile
from app.engines.configs.portion_context import PortionContext

logger = logging.getLogger(__name__)


# ── 營養素規格表 ─────────────────────────────────────────────────────────────
#
# 格式：(key, amber_or_green_threshold, red_threshold, is_limit)
#
# 益處指標（is_limit=False）的欄位語意：
#   amber_threshold = 「良好來源」門檻（pct ≥ 此值 → GREEN）
#   red_threshold   = 「不足」門檻     （pct < 此值 → RED，介中間 → AMBER）
#
# 限制指標（is_limit=True）的欄位語意：
#   amber_threshold = 「開始注意」門檻（pct ≥ 此值 → AMBER）
#   red_threshold   = 「需限制」門檻   （pct ≥ 此值 → RED）
#
# 參考：
#   DV 值來源：NutritionReference.DV（IOM DRI 2006 / 台灣 DRI 第八版）
#   MRV 值來源：NutritionReference.MRV（WHO / AHA / ADA 指引）
_ITEM_SPECS: List[Tuple[str, float, float, bool]] = [
    # (key,            amber_or_green, red,  is_limit)
    ("protein",        15.0,           5.0,  False),  # 蛋白質：DV 50g，≥15% 良好，<5% 不足
    ("fiber",          15.0,           5.0,  False),  # 膳食纖維：DV 25g，≥15% 良好，<5% 不足
    ("sodium",         10.0,           30.0, True),   # 鈉：MRV 2000mg，<10% 安全，≥30% 需限制
    ("sugar",          10.0,           30.0, True),   # 糖：MRV 50g，   <10% 安全，≥30% 需限制
    ("saturated_fat",  10.0,           30.0, True),   # 飽和脂肪：MRV 20g，<10% 安全，≥30% 需限制
    ("calcium",        15.0,           5.0,  False),  # 鈣：DV 1000mg，≥15% 良好，<5% 不足
]

# 熱量獨立計算（不在 _ITEM_SPECS 迴圈中，邏輯略有不同）
# 參考：FDA 低熱量食品定義：每份 < 40kcal；一般成人 DV = 2000kcal
# 來源：FDA Food Labeling Guide, 2013
_CALORIE_AMBER = 120.0   # kcal/100g：低於此值 → GREEN（低熱量）
_CALORIE_RED   = 300.0   # kcal/100g：高於此值 → RED （高熱量）

# 中文名稱對照表（key → 顯示名稱）
_NUTRIENT_ZH: Dict[str, str] = {
    "calories":      "熱量",
    "protein":       "蛋白質",
    "fiber":         "膳食纖維",
    "sodium":        "鈉",
    "sugar":         "糖",
    "saturated_fat": "飽和脂肪",
    "calcium":       "鈣",
}

# tooltip 說明文字：解釋每種營養素的燈號判斷標準與參考來源
# 前端 NutriLensCard 在 hover 時顯示此文字
_TOOLTIP_ZH: Dict[str, str] = {
    "calories": (
        "每 100g 熱量。低熱量：< 120kcal（綠），中：120–300kcal（黃），高：> 300kcal（紅）。"
        "FDA 低熱量食品定義：每份 < 40kcal。"
    ),
    "protein": (
        "蛋白質佔每日建議量（DV 50g）的百分比。"
        "≥ 15% DV = 良好來源（綠），5–15% = 部分來源（黃），< 5% = 含量不足（紅）。"
    ),
    "fiber": (
        "膳食纖維佔每日建議量（DV 25g）的百分比。"
        "≥ 15% DV = 良好來源（綠），5–15% = 部分來源（黃），< 5% = 含量不足（紅）。"
    ),
    "sodium": (
        "鈉佔每日上限（MRV 2000mg）的百分比。"
        "< 10% MRV = 低鈉（綠），10–30% = 中等（黃），> 30% = 高鈉（紅）。"
        "WHO 建議每日鈉攝取 < 2000mg（約 5g 食鹽）。"
        "來源：WHO Guideline: Sodium intake for adults and children, 2023。"
    ),
    "sugar": (
        "糖佔每日上限（MRV 50g）的百分比。"
        "< 10% MRV = 低糖（綠），10–30% = 中等（黃），> 30% = 高糖（紅）。"
        "WHO 建議每日遊離糖 < 10% 總能量（約 50g）。"
        "來源：WHO Guideline: Sugars intake for adults and children, 2015。"
    ),
    "saturated_fat": (
        "飽和脂肪佔每日上限（MRV 20g）的百分比。"
        "< 10% MRV = 低（綠），10–30% = 中等（黃），> 30% = 高（紅）。"
        "AHA 建議飽和脂肪 < 7% 總熱量。"
        "來源：Sacks FM et al. Circulation 2017; AHA Dietary Guidelines。"
    ),
    "calcium": (
        "鈣佔每日建議量（DV 1000mg）的百分比。"
        "≥ 15% DV = 良好來源（綠），5–15% = 部分來源（黃），< 5% = 含量不足（紅）。"
    ),
}


def _fmt(value: float, unit: str) -> str:
    """
    將數值格式化為顯示字串（含單位）。

    格式規則（避免過多或過少小數位）：
        0.0         → "0g"（直接顯示整數 0）
        0.001~0.99  → 保留兩位小數，例如 "0.05g"
        1.0~9.99    → 保留一位小數，例如 "3.6g"
        10.0 以上   → 取整數，例如 "320mg"

    Args:
        value: 數值（float）
        unit:  單位字串，例如 "g"、"mg"、"kcal"

    Returns:
        格式化後的顯示字串，例如 "31.0g"、"320mg"、"165kcal"
    """
    if value == 0.0:
        return f"0{unit}"
    if value < 1.0:
        return f"{value:.2f}{unit}"
    if value < 10.0:
        return f"{value:.1f}{unit}"
    return f"{value:.0f}{unit}"


def _benefit_light(pct: float, green_threshold: float, red_threshold: float) -> str:
    """
    益處指標（越高越好）的燈號判斷函式。

    判斷邏輯：
        pct ≥ green_threshold → GREEN（良好來源）
        pct ≥ red_threshold   → AMBER（部分來源）
        pct <  red_threshold  → RED  （含量不足）

    Args:
        pct:             實際含量佔 DV 的百分比（%）
        green_threshold: GREEN 門檻（%），預設 15.0
        red_threshold:   RED/AMBER 分界（%），預設 5.0

    Returns:
        TrafficLight 常數字串："GREEN" / "AMBER" / "RED"
    """
    if pct >= green_threshold:
        return TrafficLight.GREEN
    if pct >= red_threshold:
        return TrafficLight.AMBER
    return TrafficLight.RED


def _limit_light(pct: float, amber_threshold: float, red_threshold: float) -> str:
    """
    限制指標（越低越好）的燈號判斷函式。

    判斷邏輯：
        pct < amber_threshold → GREEN（安全低量）
        pct < red_threshold   → AMBER（適量注意）
        pct ≥ red_threshold   → RED  （需限制）

    Args:
        pct:             實際含量佔 MRV 的百分比（%）
        amber_threshold: AMBER 開始門檻（%），預設 10.0
        red_threshold:   RED 門檻（%），預設 30.0

    Returns:
        TrafficLight 常數字串："GREEN" / "AMBER" / "RED"
    """
    if pct < amber_threshold:
        return TrafficLight.GREEN
    if pct < red_threshold:
        return TrafficLight.AMBER
    return TrafficLight.RED


def _unit_for(key: str) -> str:
    """
    回傳指定營養素鍵名的標準單位字串。

    此對應表需與 NutritionReference.DV / MRV 的單位保持一致。
    例如蛋白質 DV = 50g → 單位為 "g"；鈉 MRV = 2000mg → 單位為 "mg"。

    Args:
        key: 系統內部營養素鍵名，例如 "protein"、"sodium"

    Returns:
        單位字串，例如 "g"、"mg"；未知 key 回傳空字串
    """
    _UNITS: Dict[str, str] = {
        "protein":       "g",
        "fiber":         "g",
        "sodium":        "mg",
        "sugar":         "g",
        "saturated_fat": "g",
        "calcium":       "mg",
    }
    return _UNITS.get(key, "")


class NutriLensService:
    """
    營養概覽 視覺化資料計算服務（純靜態方法，無狀態）。

    所有方法均為 @classmethod，不需要實例化，
    符合「Service 無狀態（Stateless）」的設計原則。

    主要入口：compute() 方法，接收 FoodEntity 回傳 NutriLensResult。
    """

    @classmethod
    def compute(
        cls,
        food_entity: FoodEntity,
        population: str = "",
    ) -> NutriLensResult:
        """
        計算單一食品的 營養概覽 視覺化資料。

        計算流程：
            1. 透過 EngineInputMapper 將 FoodEntity 轉換為 EngineFoodInput
               （統一的數值結構，含單位換算與名稱標準化）
            2. 透過 PopulationProfile 取得族群專屬的 DV / MRV
               （例如孕婦鐵質 DV = 27mg，一般成人為 10mg）
            3. 逐項計算每種營養素的百分比與燈號
            4. 若食品類別的典型攝取量非 100g，產生份量換算提示

        失敗處理：
            若 EngineInputMapper 轉換失敗（例如 FDA 資料格式異常），
            記錄 warning log 並回傳空的 NutriLensResult（items=[]），
            前端會顯示空狀態而非崩潰，符合防禦性設計原則。

        Args:
            food_entity: 食品領域實體（含完整營養素清單）
            population:  族群名稱，例如 "孕婦"、"糖尿病"；
                         空字串代表一般成人（預設 NutritionReference 的 DV/MRV）

        Returns:
            NutriLensResult：包含所有交通燈號卡片資料的 DTO
        """
        # 步驟 1：將 FoodEntity 的營養素清單轉換為結構化的 EngineFoodInput
        # EngineInputMapper 處理：名稱映射（中文→英文鍵）、單位換算、優先順序選擇
        try:
            engine_input = EngineInputMapper.from_entity(food_entity)
        except Exception as exc:
            logger.warning(
                "[NutriLensService] EngineInputMapper 失敗（%s）：%s，回傳空結果。",
                food_entity.integration_code, exc,
            )
            return cls._empty_result(food_entity)

        # 步驟 2：取得族群專屬的 DV/MRV 設定
        # PopulationProfile 封裝各族群的覆蓋值（overrides），
        # get_dv() / get_mrv() 若族群無特殊設定則回傳 NutritionReference 預設值
        pop_strat    = PopulationProfile.resolve(population)
        calories     = engine_input.calories

        # 步驟 3：計算所有營養素的燈號與百分比
        items        = cls._build_items(engine_input, pop_strat, calories)

        # 步驟 4：若典型攝取量非 100g，產生份量換算提示
        # 例如：堅果 30g/份，NutriLensService 會提示
        # 「此類食品典型一份為一份(30g)，每份熱量約 Xkcal」
        serving_note = cls._build_serving_note(food_entity.category_name or "", calories)

        return NutriLensResult(
            integration_code=food_entity.integration_code,
            sample_name_zh=food_entity.sample_name_zh,
            category_name=food_entity.category_name,
            calories=calories,
            serving_note=serving_note,
            items=items,
        )

    @classmethod
    def _build_items(cls, engine_input, pop_strat, calories: float) -> List[NutriLensItem]:
        """
        依序計算熱量及各營養素的 NutriLensItem 清單。

        順序固定為：熱量 → 蛋白質 → 纖維 → 鈉 → 糖 → 飽和脂肪 → 鈣。
        前端 NutriLensCardGrid 依此順序排列卡片，不額外排序。

        熱量卡片特殊處理：
            熱量不存在於 _ITEM_SPECS 中，因其燈號閾值以 kcal 為絕對值，
            不像其他營養素以佔 DV/MRV 百分比判斷。
            熱量佔比基準固定為 2000kcal（一般成人每日總熱量），
            此基準不隨族群調整（所有族群熱量 DV 均以 2000kcal 計算）。

        Args:
            engine_input: 標準化食品數值物件
            pop_strat:    族群營養策略（含 DV/MRV 覆蓋值）
            calories:     每 100g 熱量（kcal）

        Returns:
            NutriLensItem 清單
        """
        items: List[NutriLensItem] = []

        # ── 熱量卡片（特殊處理，燈號依絕對值判斷）───────────────────────
        # 燈號：< 120kcal → GREEN；120–300kcal → AMBER；> 300kcal → RED
        # 百分比基準：2000kcal/day（一般成人每日熱量需求，WHO/IOM 建議值）
        cal_light = (
            TrafficLight.GREEN if calories < _CALORIE_AMBER
            else TrafficLight.AMBER if calories < _CALORIE_RED
            else TrafficLight.RED
        )
        cal_pct = round(calories / 2000.0 * 100.0, 1)  # 佔每日 2000kcal 的百分比
        items.append(NutriLensItem(
            key="calories",
            name_zh=_NUTRIENT_ZH["calories"],
            light=cal_light,
            is_limit=True,        # 熱量屬限制指標（不宜過高）
            display_value=_fmt(calories, "kcal"),
            dv_pct=cal_pct,
            ref_value=2000.0,     # 每日熱量參考值（kcal）
            unit="kcal",
            tooltip_zh=_TOOLTIP_ZH["calories"],
        ))

        # ── 其他營養素（依 _ITEM_SPECS 規格表計算）──────────────────────
        for key, amber, red, is_limit in _ITEM_SPECS:
            # 從 EngineFoodInput 取得該營養素的實際含量
            actual = getattr(engine_input, key, 0.0)

            if is_limit:
                # 限制指標：以 MRV（最大建議量）為基準計算百分比
                # pop_strat.get_mrv() 若族群有特殊 MRV 設定則使用族群值，否則用預設值
                ref = pop_strat.get_mrv(key, NutritionReference.MRV.get(key, 1.0))
                pct = round(actual / ref * 100.0, 1) if ref > 0 else 0.0
                light = _limit_light(pct, amber, red)
                unit_str = _unit_for(key)
            else:
                # 益處指標：以 DV（每日建議量）為基準計算百分比
                # pop_strat.get_dv() 若族群排除此指標（dv=None）則使用 NutritionReference 預設值
                ref = pop_strat.get_dv(key, NutritionReference.DV.get(key, 1.0)) \
                      or NutritionReference.DV.get(key, 1.0)
                pct = round(actual / ref * 100.0, 1) if ref > 0 else 0.0
                light = _benefit_light(pct, amber, red)
                unit_str = _unit_for(key)

            items.append(NutriLensItem(
                key=key,
                name_zh=_NUTRIENT_ZH.get(key, key),
                light=light,
                is_limit=is_limit,
                display_value=_fmt(actual, unit_str),
                dv_pct=pct,
                ref_value=ref,
                unit=unit_str,
                tooltip_zh=_TOOLTIP_ZH.get(key, ""),
            ))

        return items

    @staticmethod
    def _build_serving_note(category: str, calories: float) -> Optional[str]:
        """
        生成份量換算提示文字。

        針對典型攝取量非 100g 的食品類別生成提示，
        讓使用者了解實際一份食品的熱量（而非每 100g 的帳面數值）。

        例如：
            堅果類（typical_g=30g）→ 「此類食品典型一份為一份(30g)，每份熱量約 49kcal」
            牛奶（typical_g=240g）→「此類食品典型一份為一杯(240ml)，每份熱量約 148kcal」
            雞胸肉（typical_g=100g）→ 回傳 None（不需要提示，與卡片數值相同）

        Args:
            category: 食品分類名稱
            calories: 每 100g 熱量（kcal）

        Returns:
            份量換算提示字串；若典型份量 = 100g 則回傳 None
        """
        info = PortionContext.get(category)
        # 典型份量 = 100g 時不需要提示（卡片數值即為一份份量）
        if info.typical_g != 100.0:
            return (
                f"此類食品典型一份為 {info.unit_label}，"
                f"以實際份量換算，每份熱量約 {calories * info.typical_g / 100:.0f}kcal。"
                "圖表數值均以每 100g 計算。"
            )
        return None

    @staticmethod
    def _empty_result(food_entity: FoodEntity) -> NutriLensResult:
        """
        EngineInputMapper 轉換失敗時的安全回退（Fallback）結果。

        回傳空 items 的 NutriLensResult，前端顯示空狀態而非崩潰，
        符合防禦性設計（Defensive Design）原則。

        Args:
            food_entity: 轉換失敗的食品實體（用於填入基本識別資訊）

        Returns:
            items=[] 的空 NutriLensResult
        """
        return NutriLensResult(
            integration_code=food_entity.integration_code,
            sample_name_zh=food_entity.sample_name_zh,
            category_name=food_entity.category_name,
            calories=0.0,
            serving_note=None,
            items=[],  # 空清單，前端顯示空狀態
        )