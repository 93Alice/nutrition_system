from typing import Any, Dict, List

from app.engines.schemas.engine_output_dto import ScoringOutput
from app.domain.services.scoring_policy import ScoringPolicy
from app.engines.configs.portion_context import PortionContext
from app.application.interpreters.i_analysis_interpreter import IAnalysisInterpreter
from app.application.interpreters.nova_interpreter import NovaInterpreter
from app.application.interpreters.glycemic_interpreter import GlycemicInterpreter
from app.application.interpreters.protein_interpreter import ProteinInterpreter
from app.application.interpreters.risk_interpreter import RiskInterpreter
from app.application.interpreters.population_interpreter import PopulationInterpreter

# 聚合解譯器：整合多個專責解譯器，生成完整的分析說明列表
# 採用責任鏈設計，每個解譯器處理一個特定面向

class AggregateInterpreter(IAnalysisInterpreter):

    def interpret(
        self,
        scoring_output: ScoringOutput,
        calories: float,
        category: str = "",
        population: str = "",
    ) -> Dict[str, Any]:
        # 解譯流程（依序執行）：
        #
        # 1. PopulationInterpreter → 說明族群調整內容
        #    例如：「此分析依『孕婦』族群需求調整，葉酸、鐵的每日需求量已提升。」
        #
        # 2. ScoringPolicy.classify_grade → 等級說明
        #    例如：「優質營養（A 級）」
        #
        # 3. RiskInterpreter.calorie_risk_note → 熱量密度警示
        #    calories > 400 kcal/100g → 「高熱量警示：此食品能量密度極高」
        #
        # 4. NovaInterpreter → NOVA 加工程度說明
        #    NOVA 3/4 時附加說明
        #
        # 5. GlycemicInterpreter → 升糖負荷說明
        #    GL 中等或高時附加說明
        #
        # 6. PortionContext.build_context_note → 份量換算提示
        #    例如堅果類：「典型一份 30g（1/3 杯），份量調整後評分約 27.6」
        #
        # 7. RiskInterpreter.fat_quality_notes → 脂肪品質說明
        #    Omega-3 充足或 Omega-6:3 比例失衡時附加說明
        #
        # 8. ProteinInterpreter → 蛋白質品質說明
        #    有胺基酸數據時說明 PDCAAS 評分與品質等級        
        score         = scoring_output.final_score
        contributions = scoring_output.contributions
        adjustments   = scoring_output.adjustments
        meta          = scoring_output.metadata

        notes: List[str] = []

        notes.extend(PopulationInterpreter.interpret(population))

        _, grade_label = ScoringPolicy.classify_grade(score)
        notes.append(grade_label)

        cal_risk = RiskInterpreter.calorie_risk_note(calories)
        if cal_risk:
            notes.append(cal_risk)

        nova_note = NovaInterpreter.interpret(meta.nova_level)
        if nova_note:
            notes.append(nova_note)

        gl_note = GlycemicInterpreter.interpret(
            gl_value=meta.gl_value,
            gi_estimate=meta.gi_estimate,
        )
        if gl_note:
            notes.append(gl_note)

        portion_note = PortionContext.build_context_note(category, score)
        if portion_note:
            notes.append(portion_note)

        notes.extend(RiskInterpreter.fat_quality_notes(contributions, adjustments))

        notes.extend(RiskInterpreter.absorption_notes(adjustments))

        protein_note = ProteinInterpreter.interpret(meta.protein_quality)
        if protein_note:
            notes.append(protein_note)

        grade, _ = ScoringPolicy.classify_grade(score)

        positives, negatives = RiskInterpreter.rank_contributors(contributions)

        return {
            "score":        score,
            "grade":        grade,
            "rating":       "優良" if score >= 80 else ("普通" if score >= 50 else "偏差"),
            "key_benefits": positives,
            "concerns":     negatives,
            "notes":        notes,
            "risk_level":   scoring_output.risk_level,
        }