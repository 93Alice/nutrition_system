from typing import Tuple

# 評分等級政策：將 0–100 分的最終評分轉換為等級標籤
class ScoringPolicy:

    @staticmethod
    def classify_grade(score: float) -> Tuple[str, str]:
        # 等級對照表：
        #   ≥ 80 分 → "A"（優質營養）
        #   ≥ 60 分 → "B"（營養均衡）
        #   ≥ 40 分 → "C"（營養普通）
        #   < 40 分 → "D"（低營養密度）
        # 此閾值設計參考 FDA 食品標示「良好來源」定義（每份 ≥ 10% DV）的概念延伸        
        if score >= 80:
            return "A", "優質營養"
        elif score >= 60:
            return "B", "營養均衡"
        elif score >= 40:
            return "C", "營養普通"
        else:
            return "D", "低營養密度"

    @staticmethod
    def get_calorie_risk(calories: float) -> str:
        if calories > 400:
            return "高熱量警示：此食品能量密度極高。"
        return ""