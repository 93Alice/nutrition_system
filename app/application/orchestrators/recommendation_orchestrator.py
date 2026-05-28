from __future__ import annotations
from typing import Dict, Optional
from app.application.dtos.recommendation_result import (
    ContributionResult,
    NutrientResult,
    RecommendationResult,
    WarningResult,
)
from app.application.factories.engine_input_factory import EngineInputFactory
from app.application.interpreters.aggregate_interpreter import AggregateInterpreter
from app.application.interpreters.i_analysis_interpreter import IAnalysisInterpreter
from app.application.narrative.narrative_engine import NarrativeEngine
from app.application.narrative.warning_builder import WarningBuilder
from app.domain.entities.food import FoodEntity
from app.domain.value_objects.user_context import UserContext
from app.engines.configs.normalization_profile import NormalizationProfile
from app.engines.configs.nutrition_reference import NutritionReference
from app.engines.configs.population_profile import PopulationProfile
from app.engines.policy.allergen_policy import AllergenPolicy
from app.engines.scoring_engine import ScoringEngine

# 推薦協調器：協調單一食品完整分析流程的頂層組件
# 採用 Orchestrator 模式（非 Saga），順序協調多個服務

class RecommendationOrchestrator:

    def __init__(
        self,
        scoring_engine:  ScoringEngine,
        input_factory:   EngineInputFactory,
        interpreter:     IAnalysisInterpreter,
        allergen_policy: AllergenPolicy,
        get_profile:     callable, 
    ) -> None:
        self.scoring_engine  = scoring_engine
        self.input_factory   = input_factory
        self.interpreter     = interpreter
        self.allergen_policy = allergen_policy
        self.get_profile     = get_profile

    def get_recommendation(
        self,
        food_entity:  FoodEntity,
        user_context: Optional[UserContext] = None,
    ) -> RecommendationResult:
        # 完整分析流程：
        #
        # 1. 過敏原檢測（AllergenPolicy）
        #    在食品名稱、內容描述、俗名中搜尋使用者的過敏原關鍵字
        #    若偵測到 → 直接回傳 UNSAFE 結果（分數 0，等級 E）
        #    這是安全第一的設計：過敏原警示優先於一切分析
        #
        # 2. 建立評分引擎輸入（EngineInputFactory）
        #    FoodEntity.nutrients → EngineFoodInput
        #
        # 3. 執行評分（ScoringEngine）
        #    呼叫 ExtendedNRFModel + NormalizationProfile
        #    取得：final_score, contributions, adjustments, metadata
        #
        # 4. 解譯分析結果（AggregateInterpreter）
        #    將技術性的評分結果轉換為人類可讀的說明
        #    包含：等級判斷、熱量風險、NOVA 說明、GL 說明、蛋白質品質說明
        #
        # 5. 計算警示（WarningBuilder）
        #    根據特定閾值判斷是否需要警告：
        #    - trans_fat ≥ 30% MRV → danger（反式脂肪警示）
        #    - NOVA 4 → warning（超加工食品警示）
        #    - GL > 20 → warning（高升糖負荷警示）
        #    - sodium ≥ 60% MRV → danger（高鈉警示）
        #
        # 6. 生成文字說明（NarrativeEngine）
        #    生成 2–5 段自然語言說明，面向一般消費者
        #
        # 7. 建立貢獻清單（_build_contributions）
        #    將 contributions dict 轉換為帶中文說明的結構化清單
        #    正向貢獻（按分數降序）→ 負向貢獻（按絕對值降序）

        allergens  = user_context.allergens if user_context else []
        population = getattr(user_context, "population", "") if user_context else ""

        core_nutrients = [
            NutrientResult(name=n.name, value=n.value, unit=n.unit)
            for n in food_entity.nutrients
        ]

        is_unsafe, allergen_reason = self.allergen_policy.check(food_entity, allergens)
        if is_unsafe:
            return RecommendationResult(
                integration_code=food_entity.integration_code,
                sample_name_zh=food_entity.sample_name_zh,
                category_name=food_entity.category_name,
                nutrition_score=0.0,
                grade="E",
                risk_level="UNSAFE",
                nova_level=None,
                gi_estimate=None,
                gl_value=None,
                protein_quality=None,
                warnings=[WarningResult(level="safe_flag", message=allergen_reason)],
                analysis_notes=[f"安全性不合格：{allergen_reason}"],
                explanations=["此食品包含您設定的過敏原，無法提供一般營養建議。"],
                contributions=[],
                core_nutrients=core_nutrients,
            )

        engine_input = self.input_factory.create_input(
            integration_code=food_entity.integration_code,
            nutrients=food_entity.nutrients,
        )

        profile: NormalizationProfile = self.get_profile()
        scoring_output = self.scoring_engine.execute(
            data=engine_input,
            category=food_entity.category_name or "",
            population=population,
            profile=profile,
        )

        analysis = self.interpreter.interpret(
            scoring_output=scoring_output,
            calories=engine_input.calories,
            category=food_entity.category_name or "",
            population=population,
        )

        meta = scoring_output.metadata

        nutrient_pcts = self._compute_nutrient_pcts(engine_input, population)
        warnings = WarningBuilder.build(
            contributions=scoring_output.contributions,
            adjustments=scoring_output.adjustments,
            metadata=meta,
            nutrient_pcts=nutrient_pcts,
        )

        explanations = NarrativeEngine.generate(
            score=scoring_output.final_score,
            contributions=scoring_output.contributions,
            adjustments=scoring_output.adjustments,
            metadata=meta,
            food_name=food_entity.sample_name_zh,
            category=food_entity.category_name or "",
            population=population,
        )

        contribution_list = self._build_contributions(scoring_output.contributions)

        return RecommendationResult(
            integration_code=food_entity.integration_code,
            sample_name_zh=food_entity.sample_name_zh,
            category_name=food_entity.category_name,

            nutrition_score=scoring_output.final_score,
            grade=analysis["grade"],
            risk_level=scoring_output.risk_level,

            nova_level=meta.nova_level,
            gi_estimate=meta.gi_estimate,
            gl_value=meta.gl_value,
            protein_quality=meta.protein_quality,

            warnings=warnings,
            analysis_notes=analysis["notes"],
            explanations=explanations,

            contributions=contribution_list,
            core_nutrients=core_nutrients,
        )


    @staticmethod
    def _compute_nutrient_pcts(
        engine_input,
        population: str,
    ) -> Dict[str, float]:
        # 計算關鍵限制性營養素佔 MRV 的百分比
        # 供 WarningBuilder 判斷是否觸發警示用
        # 注意：使用族群專屬的 MRV（如 CKD 族群鈉 MRV = 1000mg）        
        pop_strat = PopulationProfile.resolve(population)

        def pct(actual: float, mrv: float) -> float:
            return (actual / mrv * 100.0) if mrv > 0 else 0.0

        return {
            "sodium":        pct(engine_input.sodium,
                                 pop_strat.get_mrv("sodium",        NutritionReference.MRV["sodium"])),
            "sugar":         pct(engine_input.sugar,
                                 pop_strat.get_mrv("sugar",         NutritionReference.MRV["sugar"])),
            "saturated_fat": pct(engine_input.saturated_fat,
                                 pop_strat.get_mrv("saturated_fat", NutritionReference.MRV["saturated_fat"])),
            "cholesterol":   pct(engine_input.cholesterol,
                                 NutritionReference.MRV.get("cholesterol", 300.0)),
            "trans_fat":     pct(engine_input.trans_fat,
                                 NutritionReference.MRV.get("trans_fat", 2.0)),
        }

    @staticmethod
    def _build_contributions(
        contributions: Dict[str, float],
    ) -> list[ContributionResult]:
        _NUTRIENT_ZH: Dict[str, str] = {
            "protein":                "蛋白質",
            "fiber":                  "膳食纖維",
            "vitamin_a":              "維生素 A",
            "vitamin_c":              "維生素 C",
            "calcium":                "鈣",
            "iron":                   "鐵",
            "potassium":              "鉀",
            "magnesium":              "鎂",
            "vitamin_d":              "維生素 D",
            "vitamin_b1":             "維生素 B1",
            "vitamin_b2":             "維生素 B2",
            "niacin":                 "菸鹼素",
            "folate":                 "葉酸",
            "zinc":                   "鋅",
            "phosphorus":             "磷",
            "saturated_fat":          "飽和脂肪",
            "sodium":                 "鈉",
            "sugar":                  "糖",
            "cholesterol":            "膽固醇",
            "trans_fat":              "反式脂肪",
            "omega3":                 "Omega-3 脂肪酸",
            "omega3_category_bonus":  "Omega-3 類別加成",
            "mufa_quality":           "單元不飽和脂肪",
            "omega6_omega3_ratio":    "Omega-6:3 比例",
            "nova_processing":        "加工程度",
            "satiety_penalty":        "飽足感不足",
            "base_offset":            "類別基準調整",
            "refined_starch_penalty": "精製澱粉",
            "glycemic_load":          "升糖負荷",
            "protein_quality":        "蛋白質品質加成",
            "vc_iron_synergy":        "維生素 C-鐵協同",
        }

        _POSITIVE_DESC: Dict[str, str] = {
            "protein":         "優質蛋白質來源，有助於肌肉合成與修復",
            "fiber":           "膳食纖維豐富，促進腸道健康並增加飽足感",
            "vitamin_a":       "維生素 A 充足，有益於視力保護與免疫功能",
            "vitamin_c":       "維生素 C 含量高，抗氧化並促進鐵的吸收",
            "calcium":         "鈣質豐富，有助於骨骼與牙齒健康",
            "iron":            "鐵質充足，有助於預防缺鐵性貧血",
            "potassium":       "鉀含量高，有益於血壓調節",
            "magnesium":       "鎂含量充足，參與超過 300 種酵素反應",
            "vitamin_d":       "維生素 D 良好，有益於鈣吸收與骨骼健康",
            "folate":          "葉酸含量充足，對細胞分裂與孕期特別重要",
            "zinc":            "鋅含量佳，支持免疫功能與傷口癒合",
            "omega3":          "含有 Omega-3 脂肪酸，有助於抗發炎與心血管健康",
            "mufa_quality":    "單元不飽和脂肪比例良好，地中海飲食風格",
            "vc_iron_synergy": "維生素 C 與鐵的協同效應，提升鐵的實際吸收率",
            "protein_quality": "必需胺基酸組成完整，蛋白質生物利用率高",
        }

        _NEGATIVE_DESC: Dict[str, str] = {
            "saturated_fat":          "飽和脂肪偏高，長期過量與 LDL 膽固醇升高相關",
            "sodium":                 "鈉含量較高，長期過量攝取與高血壓風險相關",
            "sugar":                  "糖分偏高，過量攝取可能影響血糖穩定與體重管理",
            "trans_fat":              "含有反式脂肪，WHO 建議每日攝取量不超過 2g",
            "cholesterol":            "膽固醇含量較高，心血管高風險族群需注意",
            "nova_processing":        "屬於高度加工食品，含工業添加物，建議控制頻率",
            "refined_starch_penalty": "含較多精製澱粉，升糖效應較快",
            "glycemic_load":          "升糖負荷偏高，建議搭配蛋白質或脂肪減緩血糖波動",
            "omega6_omega3_ratio":    "Omega-6:Omega-3 比例失衡，可能促進慢性發炎",
            "satiety_penalty":        "此類食品飽足感較低，容易攝取超量",
        }

        positive_items = sorted(
            [(k, v) for k, v in contributions.items() if v > 0],
            key=lambda x: x[1], reverse=True,
        )
        negative_items = sorted(
            [(k, v) for k, v in contributions.items() if v < 0],
            key=lambda x: x[1],
        )

        result: list[ContributionResult] = []
        for key, score in positive_items + negative_items:
            zh        = _NUTRIENT_ZH.get(key, key)
            direction = "positive" if score > 0 else "negative"
            abs_score = round(abs(score), 2)
            if direction == "positive":
                desc_body = _POSITIVE_DESC.get(key, f"{zh}對評分有正向貢獻")
                desc = f"+{abs_score:.1f}分：{desc_body}"
            else:
                desc_body = _NEGATIVE_DESC.get(key, f"{zh}含量偏高，造成扣分")
                desc = f"-{abs_score:.1f}分：{desc_body}"

            result.append(ContributionResult(
                key=key,
                name_zh=zh,
                score=abs_score,
                direction=direction,
                description=desc,
            ))

        return result