from dataclasses import dataclass, field
from typing import Dict, Any

from app.engines.schemas.engine_dto import EngineFoodInput
from app.engines.scoring.interfaces import IScoringModel
from app.engines.configs.nutrition_reference import NutritionReference
from app.engines.configs.weight_policy import WeightPolicy
from app.engines.configs.category_policy import CategoryPolicy
from app.engines.configs.bioavailability import BioavailabilityConfig
from app.engines.configs.glycemic_policy import GlycemicPolicy
from app.engines.configs.collinearity_policy import CollinearityPolicy
from app.engines.configs.population_profile import PopulationProfile
from app.engines.configs.nova_classifier import NovaClassifier
from app.engines.configs.gi_reference import GIReference
from app.engines.calculations.nutrient_calculator import NutrientCalculator

# 擴充型 NRF 評分模型（Extended Nutrient-Rich Food Index）
#
# ──────────────────────────────────────────────────────────────────
# 理論基礎：
#   NRF 模型由 Drewnowski et al. (2005, Am J Clin Nutr) 提出
#   原始公式：NRF = Σ(正向營養素比例) − Σ(限制性營養素比例)
#   本系統在原始 NRF 基礎上進行多項擴充：
#     ① 非線性懲罰（threshold_penalty）取代線性懲罰
#     ② NOVA 加工程度扣分
#     ③ 升糖負荷（GL）懲罰
#     ④ Omega-3 / MUFA 加分
#     ⑤ 蛋白質品質加成（PDCAAS）
#     ⑥ 共線性阻尼（CollinearityPolicy）
#     ⑦ 生物利用率校正（BioavailabilityConfig）
#     ⑧ 族群化 DV / MRV（PopulationProfile）
# ──────────────────────────────────────────────────────────────────
#
# 評分計算流程：
#   1. 計算熱量因子（e_factor）將每 100g 值標準化為每 2000kcal 密度
#   2. 計算 15 種正向營養素的比例得分（含生物利用率校正）
#   3. 計算維生素 C-鐵協同加成（vc_iron_synergy）
#   4. 計算鈣-鋅拮抗校正（ca_zn_antagonism）
#   5. 計算 5 種限制性營養素的非線性懲罰（含類別調整）
#   6. 計算 NOVA 加工程度懲罰
#   7. 計算升糖負荷（GL）懲罰
#   8. 計算精製澱粉懲罰（refined starch penalty）
#   9. 計算 Omega-3 加分（ALA + EPA/DHA）
#  10. 計算 Omega-6:Omega-3 比例懲罰
#  11. 計算 MUFA（單元不飽和脂肪）加分（堅果類/油脂類）
#  12. 套用類別加工懲罰與飽足感懲罰
#  13. 套用類別基準偏移（base_offset）
#  14. 套用共線性阻尼（重新計算正向總分）
#  15. 計算蛋白質品質加成（胺基酸數據存在時）
#  16. 套用類別營養密度乘數（nutrient_density_bonus）
#  原始分數 = (正向總分 − 負向總分) × 密度乘數

@dataclass(frozen=True)
class ScoringBreakdown:
    raw_score: float
    contributions: Dict[str, float] = field(default_factory=dict)
    adjustments: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)


_SUGAR_LOW_THRESHOLD = 5.0
_SUGAR_HIGH_THRESHOLD = 25.0
_SODIUM_LOW_THRESHOLD = 200.0
_SODIUM_HIGH_THRESHOLD = 800.0


class ExtendedNRFModel(IScoringModel):

    def calculate_score(
        self,
        data: EngineFoodInput,
        category: str = "",
        population: str = "",
    ) -> ScoringBreakdown:


        # ── 步驟 1：初始化 ────────────────────────────────────────────
        cat_config   = CategoryPolicy.get(category)      # 食品類別調整係數
        pop_strategy = PopulationProfile.resolve(population)  # 族群需求設定
        e_factor     = NutrientCalculator.energy_factor(data.calories)       # 正向標準化因子
        neg_e_factor = NutrientCalculator.neg_energy_factor(data.calories)   # 負向標準化因子

        contributions: Dict[str, float] = {}
        adjustments: Dict[str, Any] = {}
        metadata: Dict[str, Any] = {}

        pos_score = 0.0

        # ── 步驟 2：計算 15 種正向營養素 ──────────────────────────────
        # 對每個在 NutritionReference.DV 中的營養素：
        #   a) 取得族群專屬 DV（None 表示此族群需排除該指標）
        #   b) 套用生物利用率校正（動物性 vs 植物性來源）
        #   c) 計算 positive_ratio（含遞減報酬的非線性映射）
        #   d) 乘以該營養素的權重（WeightPolicy.POSITIVE）與族群權重乘數
        for nutrient, dv_base in NutritionReference.DV.items():
            dv_val = pop_strategy.get_dv(nutrient, dv_base)
            if dv_val is None:
                contributions[nutrient] = 0.0
                adjustments[f"pop_excluded_{nutrient}"] = (
                    f"族群({pop_strategy.name}) 排除 {nutrient} 正向加分"
                )
                continue

            pop_weight_mult = pop_strategy.get_weight_multiplier(nutrient)
            base_weight = WeightPolicy.POSITIVE.get(nutrient, 1.0)
            effective_weight = base_weight * pop_weight_mult

            actual_val = getattr(data, nutrient, 0.0)
            bio_factor = self._get_bio_factor(nutrient, category)
            effective_val = actual_val * bio_factor
            if bio_factor != 1.0:
                adjustments[f"bio_{nutrient}"] = round(bio_factor, 2)

            ratio = NutrientCalculator.positive_ratio(
                actual=effective_val, dv=dv_val, e_factor=e_factor, soft_cap=1.5,
            )
            contribution = ratio * 100.0 * effective_weight
            pos_score += contribution
            contributions[nutrient] = round(contribution, 3)

        # ── 步驟 3：維生素 C-鐵協同效應 ──────────────────────────────
        # 研究顯示：同餐攝取維生素 C 可使非血基質鐵吸收率提升 30–100%
        # 公式：synergy_bonus = min(vit_c / 50, 1.0) × 0.5 × iron_contribution
        # 參考：Hallberg et al. Am J Clin Nutr 1987; Cook & Reddy Am J Clin Nutr 2001
        iron_contribution = contributions.get("iron", 0.0)
        if data.vitamin_c > 0 and iron_contribution > 0:
            synergy_bonus = NutrientCalculator.vitamin_c_iron_synergy(
                vitamin_c_mg=data.vitamin_c, iron_contribution=iron_contribution, max_boost=0.5,
            )
            if synergy_bonus > 0:
                pos_score += synergy_bonus
                contributions["vc_iron_synergy"] = round(synergy_bonus, 3)
                adjustments["vc_iron_synergy"] = round(data.vitamin_c, 2)

        # ── 步驟 4：鈣-鋅拮抗校正 ────────────────────────────────────
        # 當食品鈣含量 > 500mg/100g 時，鈣會競爭鋅的腸道吸收
        # 僅在高鈣食品中生效（如牛奶、優格等乳品）
        # 參考：Wood & Zheng. J Nutr 1997
        zinc_contribution = contributions.get("zinc", 0.0)
        if data.calcium > 500 and zinc_contribution > 0:
            antagonism_penalty = NutrientCalculator.calcium_zinc_antagonism(
                calcium_mg=data.calcium, zinc_contribution=zinc_contribution,
                threshold_mg=500.0, max_reduction=0.2,
            )
            if antagonism_penalty > 0:
                contributions["zinc"] = round(zinc_contribution - antagonism_penalty, 3)
                adjustments["ca_zn_antagonism"] = round(antagonism_penalty, 3)

        # ── 步驟 5：計算糖分懲罰 ──────────────────────────────────────
        # 糖分懲罰前先進行兩個調整：
        #   a) 纖維緩衝：高纖維可減緩糖分吸收，最多抵消 50% 的糖分懲罰
        #      （飲料類停用此緩衝，因無固態纖維）
        #   b) 天然糖折扣：水果（0.7）、乳品（0.75）、豆類（0.65）的糖分危害較低
        #      原因：天然基質中的纖維與蛋白質可減緩血糖反應
        # 糖的懲罰使用 threshold_penalty：
        #   安全閾值：5g/100g（低糖），高風險閾值：25g/100g（高糖）
        adj_sugar = data.sugar
        if not cat_config.get("fiber_buffer_disabled", False):
            if data.fiber > 0 and adj_sugar > 0:
                buffer = min(data.fiber / (adj_sugar * 0.1 + 1), 0.5)
                adj_sugar *= (1.0 - buffer)

        natural_sugar_discount = GlycemicPolicy.get_natural_sugar_discount(category)
        if natural_sugar_discount < 1.0:
            adj_sugar *= natural_sugar_discount
            adjustments["natural_sugar_discount"] = natural_sugar_discount

        mrv_sugar = pop_strategy.get_mrv("sugar", NutritionReference.MRV.get("sugar", 50.0))
        mrv_sat_fat = pop_strategy.get_mrv("saturated_fat", NutritionReference.MRV.get("saturated_fat", 20.0))
        mrv_sodium = pop_strategy.get_mrv("sodium", NutritionReference.MRV.get("sodium", 2000.0))
        mrv_cholesterol = NutritionReference.MRV.get("cholesterol", 300.0)
        mrv_trans_fat = NutritionReference.MRV.get("trans_fat", 2.0)

        def _neg_weight(key: str) -> float:
            return WeightPolicy.NEGATIVE.get(key, 1.0) * pop_strategy.get_weight_multiplier(key)

        neg_score = 0.0

        # ── 步驟 6-11：其他負向與特殊計算（見 NutrientCalculator 說明）──
        sugar_val = adj_sugar * cat_config.get("sugar_penalty_multiplier", 1.0)
        sugar_penalty = NutrientCalculator.threshold_penalty(
            actual=sugar_val, low_threshold=_SUGAR_LOW_THRESHOLD,
            high_threshold=_SUGAR_HIGH_THRESHOLD, mrv=mrv_sugar,
            e_factor=neg_e_factor, acceleration=1.5,
        ) * _neg_weight("sugar")
        neg_score += sugar_penalty
        contributions["sugar"] = round(-sugar_penalty, 3)
        
        sodium_val = data.sodium * cat_config.get("sodium_penalty_multiplier", 1.0)
        sodium_penalty = NutrientCalculator.threshold_penalty(
            actual=sodium_val, low_threshold=_SODIUM_LOW_THRESHOLD,
            high_threshold=_SODIUM_HIGH_THRESHOLD, mrv=mrv_sodium,
            e_factor=neg_e_factor, acceleration=1.4,
        ) * _neg_weight("sodium")
        neg_score += sodium_penalty
        contributions["sodium"] = round(-sodium_penalty, 3)

        sat_fat_val = data.saturated_fat * cat_config.get("saturated_fat_multiplier", 1.0)
        sat_fat_penalty = NutrientCalculator.negative_penalty(
            actual=sat_fat_val, mrv=mrv_sat_fat, e_factor=neg_e_factor,
        ) * _neg_weight("saturated_fat")
        neg_score += sat_fat_penalty
        contributions["saturated_fat"] = round(-sat_fat_penalty, 3)
        
        chol_penalty = NutrientCalculator.negative_penalty(
            actual=data.cholesterol, mrv=mrv_cholesterol, e_factor=neg_e_factor,
        ) * _neg_weight("cholesterol")
        neg_score += chol_penalty
        contributions["cholesterol"] = round(-chol_penalty, 3)

        trans_penalty = NutrientCalculator.negative_penalty(
            actual=data.trans_fat, mrv=mrv_trans_fat, e_factor=neg_e_factor,
        ) * _neg_weight("trans_fat")
        neg_score += trans_penalty
        contributions["trans_fat"] = round(-trans_penalty, 3)

        nova_level = NovaClassifier.get_level(category)
        gi_estimate = GIReference.get_gi(category=category, fiber_g=data.fiber, processing_level=nova_level)
        available_carb = max(data.total_carb - data.fiber, 0.0)
        gl_value = gi_estimate * available_carb / 100.0
        metadata["gi_estimate"] = round(gi_estimate, 1)
        metadata["gl_value"] = round(gl_value, 2)
        metadata["nova_level"] = nova_level

        gl_penalty = NutrientCalculator.glycemic_load_penalty(
            available_carb_g=available_carb, gi_estimate=gi_estimate, e_factor=neg_e_factor,
        )
        if gl_penalty > 0:
            neg_score += gl_penalty
            contributions["glycemic_load"] = round(-gl_penalty, 3)
            adjustments["gl_penalty"] = round(gl_penalty, 2)

        refined_starch_penalty = GlycemicPolicy.calc_refined_starch_penalty(
            total_carb=data.total_carb, fiber=data.fiber, sugar=data.sugar,
            category=category, mrv_sugar=mrv_sugar,
        )
        if refined_starch_penalty > 0:
            neg_score += refined_starch_penalty
            contributions["refined_starch_penalty"] = round(-refined_starch_penalty, 3)
            adjustments["refined_starch_penalty"] = round(refined_starch_penalty, 3)

        omega3_contribution = NutrientCalculator.omega3_score(
            ala=data.omega3_ala, epa=data.omega3_epa, dha=data.omega3_dha, e_factor=e_factor,
        )
        if omega3_contribution > 0:
            pos_score += omega3_contribution
            contributions["omega3"] = round(omega3_contribution, 3)

        ratio_penalty = NutrientCalculator.omega6_omega3_ratio_penalty(
            omega6=data.omega6_total, omega3=data.omega3_total, e_factor=e_factor,
        )
        if ratio_penalty > 0:
            neg_score += ratio_penalty
            contributions["omega6_omega3_ratio"] = round(-ratio_penalty, 3)
            adjustments["omega6_omega3_ratio"] = round(data.omega6_omega3_ratio, 2)

        mufa_cap = cat_config.get("unsaturated_bonus", 0.0)
        if mufa_cap > 0 and data.mufa > 0:
            mufa_contribution = NutrientCalculator.mufa_bonus(
                mufa=data.mufa,
                total_fat=data.total_fat if data.total_fat > 0 else data.saturated_fat * 2,
                bonus_cap=mufa_cap,
            )
            if mufa_contribution > 0:
                pos_score += mufa_contribution
                contributions["mufa_quality"] = round(mufa_contribution, 3)

        extra_omega3_bonus = cat_config.get("omega3_bonus", 0.0)
        if extra_omega3_bonus > 0 and data.omega3_marine > 0:
            extra = extra_omega3_bonus * min(data.omega3_marine / 0.25, 1.0)
            pos_score += extra
            contributions["omega3_category_bonus"] = round(extra, 3)

        nova_penalty = NovaClassifier.get_penalty(category)
        if nova_penalty > 0:
            neg_score += nova_penalty
            contributions["nova_processing"] = round(-nova_penalty, 3)
            adjustments["nova_level"] = nova_level

        satiety_penalty = cat_config.get("satiety_penalty", 0.0)
        if satiety_penalty > 0:
            neg_score += satiety_penalty
            contributions["satiety_penalty"] = round(-satiety_penalty, 3)

        base_offset = cat_config.get("base_offset", 0.0)
        if base_offset != 0.0:
            pos_score += base_offset
            contributions["base_offset"] = round(base_offset, 3)

        # ── 步驟 14：共線性阻尼 ───────────────────────────────────────
        # 在所有正向貢獻計算完後，統一套用共線性阻尼
        contributions = CollinearityPolicy.apply_dampening(contributions, category)
        pos_score = sum(v for v in contributions.values() if v > 0)

        # ── 步驟 15：蛋白質品質加成 ────────────────────────────────────
        # 前提：食品需有完整胺基酸數據（約 30% 的 FDA 食品有此資料）
        # 加成公式：quality_bonus = base_protein_score × (protein_quality/100) × 0.2
        # 意義：完全蛋白質（PDCAAS 接近 100）可額外獲得蛋白質基礎分數的最多 20%
        if data.has_amino_acid_data and data.protein >= 1.0:
            protein_quality = NutrientCalculator.protein_quality_score(
                protein_g=data.protein, amino_acids=data.essential_amino_acids,
            )
            if protein_quality > 0:
                base_protein_score = contributions.get("protein", 0.0)
                quality_bonus = base_protein_score * (protein_quality / 100.0) * 0.2
                if quality_bonus > 0:
                    pos_score += quality_bonus
                    contributions["protein_quality"] = round(quality_bonus, 3)
                    adjustments["protein_quality_score"] = protein_quality
                    metadata["protein_quality"] = protein_quality

        # ── 步驟 16：最終分數 ──────────────────────────────────────────
        # raw_score = (pos_score - neg_score) × nutrient_density_bonus
        # raw_score 為未標準化的原始分數，後續由 ScoringEngine 進行百分位數標準化
        density_bonus = cat_config.get("nutrient_density_bonus", 1.0)
        raw_score = (pos_score - neg_score) * density_bonus

        return ScoringBreakdown(
            raw_score=raw_score,
            contributions=contributions,
            adjustments=adjustments,
            metadata=metadata,
        )

    @staticmethod
    def _get_bio_factor(nutrient: str, category: str) -> float:
        if nutrient == "iron":
            return BioavailabilityConfig.get_iron_factor(category)
        elif nutrient == "zinc":
            return BioavailabilityConfig.get_zinc_factor(category)
        elif nutrient == "calcium":
            return BioavailabilityConfig.get_calcium_factor(category)
        return 1.0
