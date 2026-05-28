from typing import List 
from app.engines.configs.population_profile import PopulationProfile

_NUTRIENT_ZH: dict[str, str] = {
    "protein":    "蛋白質",
    "fiber":      "膳食纖維",
    "vitamin_a":  "維生素A",
    "vitamin_c":  "維生素C",
    "calcium":    "鈣",
    "iron":       "鐵",
    "potassium":  "鉀",
    "magnesium":  "鎂",
    "vitamin_d":  "維生素D",
    "vitamin_b1": "維生素B1",
    "vitamin_b2": "維生素B2",
    "niacin":     "菸鹼素",
    "folate":     "葉酸",
    "zinc":       "鋅",
    "phosphorus": "磷",
    "sodium":     "鈉",
    "sugar":      "糖",
}


class PopulationInterpreter:

    @staticmethod
    def interpret(population: str) -> List[str]:
        if not population or population == "一般成人":
            return []
 
        strategy = PopulationProfile.resolve(population)
        notes: List[str] = []
 
        notes.append(f"【族群模式】此分析依「{strategy.name}」族群需求調整。")
 
        excluded = [
            _NUTRIENT_ZH.get(n, n)
            for n, spec in strategy.overrides.items()
            if spec.dv is None
        ]
        if excluded:
            notes.append(
                f"以下指標在此族群中需限制，已從正向評分中移除：{'、'.join(excluded)}。"
            )
 
        changed_dv = [
            f"{_NUTRIENT_ZH.get(n, n)}（需求量調整）"
            for n, spec in strategy.overrides.items()
            if spec.dv is not None
        ]
        if changed_dv:
            notes.append(
                f"以下指標的每日需求量已依族群調整：{'、'.join(changed_dv)}。"
            )
 
        return notes
