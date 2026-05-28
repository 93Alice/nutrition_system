import math
from typing import Dict

# 核心數學計算函式庫：提供所有評分計算所需的數學函式
# 設計原則：
#   1. 正向指標（vitamins, protein, fiber 等）：含量越高，貢獻越大，但有遞減報酬（diminishing returns）
#   2. 負向指標（sugar, sodium, sat_fat 等）：超過閾值後懲罰快速增加（非線性）
#   3. 所有計算皆以「每 100 kcal」為基準（而非每 100g），消除不同熱量密度食品的不公平比較

class NutrientCalculator:

    REFERENCE_ENERGY = 2000.0   # 標準化基準熱量（kcal），代表一般成人每日需求
    MIN_ENERGY_GUARD = 25.0     # 最小能量保護值：避免極低熱量食品（如涼菜）的 e_factor 過大   
    MIN_NEG_ENERGY_GUARD = 100.0   

    @staticmethod
    def energy_factor(calories: float) -> float:
        # 計算熱量因子：e_factor = max(calories, 25) / 2000
        # 用途：將「每 100g」的絕對含量轉換為「每 100 kcal」的相對密度
        # 例如：雞胸肉 165kcal/100g → e_factor = 165/2000 = 0.0825
        #       每 100g 蛋白質 31g / e_factor = 375.8（理論每 2000kcal 蛋白質含量）
        return max(calories, NutrientCalculator.MIN_ENERGY_GUARD) / NutrientCalculator.REFERENCE_ENERGY

    @staticmethod
    def neg_energy_factor(calories: float) -> float:
        return max(calories, NutrientCalculator.MIN_NEG_ENERGY_GUARD) / NutrientCalculator.REFERENCE_ENERGY

    @staticmethod
    def positive_ratio(
        actual: float,
        dv: float,
        e_factor: float,
        soft_cap: float = 1.5,
    ) -> float:
        # 正向指標比例計算（帶軟性上限的非線性映射）
        #
        # 計算步驟：
        #   raw_ratio = (actual / dv) / e_factor  ← 正規化至「每日建議量的倍數」
        #
        # 非線性映射規則（避免單一超高含量食品異常高分）：
        #   raw_ratio ≤ 1.0：線性增加（ratio = raw_ratio）
        #   1.0 < raw_ratio ≤ soft_cap：開根號遞減（ratio = 1 + √(raw_ratio-1) × 0.5）
        #   raw_ratio > soft_cap：上限封頂
        #
        # 數學直覺：蛋白質已達 DV 的 150% → 增加更多蛋白質帶來的邊際效益很小        
        if dv <= 0 or e_factor <= 0:
            return 0.0

        raw_ratio = (actual / dv) / e_factor

        if raw_ratio <= 1.0:
            return raw_ratio
        elif raw_ratio <= soft_cap:
            return 1.0 + math.sqrt(raw_ratio - 1.0) * 0.5
        else:
            return 1.0 + math.sqrt(soft_cap - 1.0) * 0.5

    @staticmethod
    def diminishing_returns(
        actual: float,
        dv: float,
        e_factor: float,
        inflection: float = 1.0,
        decay_rate: float = 0.4,
    ) -> float:
        if dv <= 0 or e_factor <= 0:
            return 0.0

        ratio = (actual / dv) / e_factor

        if ratio <= inflection:
            return ratio
        else:
            excess = ratio - inflection
            return inflection + math.pow(excess, decay_rate)

    @staticmethod
    def negative_penalty(
        actual: float,
        mrv: float,
        e_factor: float,
    ) -> float:
        if mrv <= 0 or e_factor <= 0:
            return 0.0

        ratio = (actual / mrv) / e_factor

        if ratio <= 1.0:
            return ratio * 100.0
        else:
            return 100.0 + math.pow((ratio - 1.0), 1.15) * 60.0

    @staticmethod
    def threshold_penalty(
        actual: float,
        low_threshold: float,
        high_threshold: float,
        mrv: float,
        e_factor: float,
        acceleration: float = 1.5,
    ) -> float:
        # 負向指標閾值懲罰（三段式非線性懲罰）：
        #
        # 設計：模擬「低量安全、超過閾值開始增加風險、大量超標風險急劇上升」的健康風險曲線
        #
        # 三個區間：
        #   actual < low_threshold（安全區）：輕微線性懲罰（×30%）
        #   low_threshold ≤ actual < high_threshold（過渡區）：線性增加至 100%
        #   actual ≥ high_threshold（超標區）：超標懲罰 = 100 + excess^acceleration × 60
        #                                        acceleration=1.5 使懲罰加速（超標越多越嚴）
        #
        # 具體閾值（以鈉為例）：
        #   low_threshold  = 200 mg/100g（低鈉食品）
        #   high_threshold = 800 mg/100g（高鈉食品）        
        if mrv <= 0 or e_factor <= 0:
            return 0.0

        ratio = (actual / mrv) / e_factor

        if actual < low_threshold:
            return ratio * 30.0

        elif actual < high_threshold:
            low_r = (low_threshold / mrv) / e_factor
            high_r = (high_threshold / mrv) / e_factor
            t = (ratio - low_r) / max(high_r - low_r, 1e-9)
            return 30.0 + t * 70.0

        else:
            base = 100.0
            excess_ratio = ((actual - high_threshold) / mrv) / e_factor
            acceleration_term = math.pow(max(excess_ratio, 0), acceleration) * 60.0
            return base + acceleration_term

    @staticmethod
    def omega3_score(
        ala: float,
        epa: float,
        dha: float,
        e_factor: float,
        marine_dv: float = 0.25,    
        ala_dv: float = 1.6,        
        marine_weight: float = 0.5, 
    ) -> float:
        # Omega-3 脂肪酸評分
        # 分兩部分計算：
        #   1. ALA（次亞麻油酸）：植物性 Omega-3，DV = 1.6g（AI 值）
        #   2. EPA + DHA（海洋性 Omega-3）：心血管效益最強，DV = 0.25g（保守估算）
        #      marine_weight=0.5 使海洋性 Omega-3 可獲得額外加成（對應 CategoryPolicy 的 omega3_bonus）
        # 參考：Mozaffarian & Rimm, JAMA 2006; EFSA Omega-3 opinion 2012        
        if e_factor <= 0:
            return 0.0

        ala_ratio = NutrientCalculator.diminishing_returns(
            ala, ala_dv, e_factor, inflection=1.0, decay_rate=0.4,
        )
        ala_score = ala_ratio * 100.0

        marine = epa + dha
        marine_ratio = NutrientCalculator.positive_ratio(marine, marine_dv, e_factor, soft_cap=2.0)
        marine_score = marine_ratio * 100.0 * marine_weight

        return ala_score + marine_score

    @staticmethod
    def omega6_omega3_ratio_penalty(
        omega6: float,
        omega3: float,
        e_factor: float,
        ideal_ratio: float = 4.0,  
        penalty_cap: float = 30.0,  
    ) -> float:
        if omega3 <= 0:
            return 0.0
        if omega6 <= 0:
            return 0.0

        ratio = omega6 / omega3
        if ratio <= ideal_ratio:
            return 0.0

        excess = ratio - ideal_ratio
        raw_penalty = math.log1p(excess) * (penalty_cap / math.log1p(ideal_ratio * 4))
        return min(raw_penalty, penalty_cap)

    @staticmethod
    def mufa_bonus(
        mufa: float,
        total_fat: float,
        bonus_cap: float = 8.0,
        target_ratio: float = 0.35,   
    ) -> float:

        if total_fat <= 0 or mufa <= 0 or bonus_cap <= 0:
            return 0.0

        ratio = mufa / total_fat
        quality = min(ratio / target_ratio, 1.0)
        return bonus_cap * quality

    @staticmethod
    def vitamin_c_iron_synergy(
        vitamin_c_mg: float,
        iron_contribution: float,
        max_boost: float = 0.5,
    ) -> float:

        if vitamin_c_mg <= 0 or iron_contribution <= 0:
            return 0.0

        boost_factor = min(vitamin_c_mg / 50.0, 1.0) * max_boost
        return iron_contribution * boost_factor

    @staticmethod
    def calcium_zinc_antagonism(
        calcium_mg: float,
        zinc_contribution: float,
        threshold_mg: float = 500.0,
        max_reduction: float = 0.2,
    ) -> float:

        if calcium_mg <= threshold_mg or zinc_contribution <= 0:
            return 0.0

        excess_ratio = (calcium_mg - threshold_mg) / threshold_mg
        reduction = min(excess_ratio * max_reduction, max_reduction)
        return zinc_contribution * reduction

    @staticmethod
    def satiety_score(
        protein_g: float,
        fiber_g: float,
        moisture_g: float,
        calories: float,
        protein_weight: float = 0.5,
        fiber_weight: float = 0.3,
        water_weight: float = 0.2,
    ) -> float:

        if calories <= 0:
            return 50.0

        protein_factor = min(protein_g / 30.0, 1.0)
        fiber_factor = min(fiber_g / 10.0, 1.0)
        water_factor = min(moisture_g / 80.0, 1.0)

        raw_satiety = (
            protein_factor * protein_weight
            + fiber_factor * fiber_weight
            + water_factor * water_weight
        ) * 100.0

        density_penalty = max(calories / 500.0 - 0.2, 0) * 20.0
        return max(raw_satiety - density_penalty, 0.0)

    @staticmethod
    def protein_quality_score(
        protein_g: float,
        amino_acids: Dict[str, float],
    ) -> float:
        # 蛋白質品質評分（近似 PDCAAS 方法）
        # PDCAAS（Protein Digestibility Corrected Amino Acid Score）是 FAO/WHO 評估蛋白質品質的標準方法
        # 本系統使用胺基酸評分（Amino Acid Score）計算，未做消化率校正
        #
        # 計算步驟：
        #   1. 計算每種必需胺基酸的評分 = min(actual_mg_per_g / reference_pattern_mg_per_g, 1.0)
        #   2. 找出最低評分（Limiting Amino Acid Score）
        #   3. 最終品質評分 = limiting_score × 100
        #
        # 參考胺基酸模式（mg/g 蛋白質）來自 FAO/WHO/UNU 1985 建議值：
        #   離胺酸 45, 白胺酸 59, 異白胺酸 30, 纈胺酸 26, 甲硫胺酸+胱胺酸 25, ...
        # 注意：FDA 資料庫中僅部分食品有胺基酸完整數據        

        if protein_g < 1.0 or not amino_acids:
            return 0.0

        reference_pattern: Dict[str, float] = {
            "thr": 15.0,
            "val": 26.0,
            "met": 25.0,  
            "ile": 30.0,
            "leu": 59.0,
            "phe": 47.0,  
            "lys": 45.0,
            "trp": 6.0,
        }

        scores = []
        for aa_key, ref_mg_per_g in reference_pattern.items():
            actual_g = amino_acids.get(aa_key, 0.0)
            if actual_g <= 0:
                continue

            actual_mg_per_g = (actual_g * 1000.0) / protein_g
            score = min(actual_mg_per_g / ref_mg_per_g, 1.0)
            scores.append(score)

        if not scores:
            return 0.0

        limiting_score = min(scores)
        return round(limiting_score * 100.0, 1)

    @staticmethod
    def glycemic_load_penalty(
        available_carb_g: float,
        gi_estimate: float,
        e_factor: float,
        gl_threshold: float = 10.0,
        gl_high: float = 20.0,
        penalty_cap: float = 25.0,
    ) -> float:
        # 升糖負荷（GL）懲罰計算
        # GL = GI × 可利用碳水化合物（g）÷ 100
        # 可利用碳水化合物 = 總碳水化合物 - 膳食纖維（膳食纖維不升血糖）
        # 懲罰只在 GL > 10 時啟動（低升糖食品不受懲罰）        
        if available_carb_g <= 0 or gi_estimate <= 0 or e_factor <= 0:
            return 0.0

        gl = gi_estimate * available_carb_g / 100.0
        normalized_gl = gl / e_factor

        if normalized_gl < gl_threshold:
            return 0.0
        elif normalized_gl < gl_high:
            t = (normalized_gl - gl_threshold) / (gl_high - gl_threshold)
            return t * (penalty_cap * 0.5)
        else:
            excess = normalized_gl - gl_high
            return min((penalty_cap * 0.5) + math.pow(excess, 1.3) * 2.0, penalty_cap)
