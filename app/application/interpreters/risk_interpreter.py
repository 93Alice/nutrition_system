from typing import Dict, List, Optional, Tuple

_NUTRIENT_ZH: Dict[str, str] = {
    "protein":                "蛋白質",
    "fiber":                  "膳食纖維",
    "vitamin_a":              "維生素A",
    "vitamin_c":              "維生素C",
    "calcium":                "鈣",
    "iron":                   "鐵",
    "potassium":              "鉀",
    "magnesium":              "鎂",
    "vitamin_d":              "維生素D",
    "vitamin_b1":             "維生素B1",
    "vitamin_b2":             "維生素B2",
    "niacin":                 "菸鹼素",
    "folate":                 "葉酸",
    "zinc":                   "鋅",
    "phosphorus":             "磷",
    "saturated_fat":          "飽和脂肪",
    "sodium":                 "鈉",
    "sugar":                  "糖",
    "cholesterol":            "膽固醇",
    "trans_fat":              "反式脂肪",
    "omega3":                 "Omega-3脂肪酸",
    "omega3_category_bonus":  "Omega-3類別加成",
    "mufa_quality":           "單元不飽和脂肪",
    "omega6_omega3_ratio":    "Omega-6:3比例",
    "nova_processing":        "加工程度",
    "satiety_penalty":        "飽足感不足",
    "base_offset":            "類別基準調整",
    "refined_starch_penalty": "精製澱粉",
    "glycemic_load":          "升糖負荷",
    "protein_quality":        "蛋白質品質加成",
    "vc_iron_synergy":        "維生素C-鐵協同",
}


class RiskInterpreter:

    @staticmethod
    def rank_contributors(
        contributions: Dict[str, float],
        top_n:    int = 3,
        bottom_n: int = 2,
    ) -> Tuple[List[str], List[str]]:
        if not contributions:
            return [], []

        sorted_contrib = sorted(contributions.items(), key=lambda x: x[1], reverse=True)
        positives = [name for name, val in sorted_contrib if val > 0][:top_n]
        negatives = [name for name, val in sorted_contrib if val < 0][-bottom_n:]
        return positives, negatives

    @staticmethod
    def calorie_risk_note(calories: float) -> Optional[str]:
        if calories > 400:
            return "高熱量警示：此食品能量密度極高。"
        return None
    
    @staticmethod
    def nutrient_summary_note(
        score:     float,
        positives: List[str],
        negatives: List[str],
        calories:  float,
    ) -> Optional[str]:
        if score >= 80:
            pos_zh = "、".join(
                _NUTRIENT_ZH.get(n, n) for n in positives if n in _NUTRIENT_ZH
            )
            if pos_zh:
                base = f"此食品富含 {pos_zh}，是優質營養來源。"
                if calories > 250:
                    base += "雖然熱量密度較高，但富含高品質關鍵營養素，建議控制份量。"
                return base
            return None
 
        if score >= 50:
            if negatives:
                neg_zh = "、".join(
                    _NUTRIENT_ZH.get(n, n) for n in negatives if n in _NUTRIENT_ZH
                )
                if neg_zh:
                    return f"注意：{neg_zh} 含量相對偏高，建議搭配清淡食物。"
            return "營養價值尚可，建議搭配原型食物。"

        if negatives:
            neg_zh = "、".join(
                _NUTRIENT_ZH.get(n, n) for n in negatives if n in _NUTRIENT_ZH
            )
            if neg_zh:
                return f"警示：{neg_zh} 嚴重超標，長期攝取可能造成代謝負擔。"
        return "警示：營養密度極低，可能造成代謝負擔。"

    @staticmethod
    def fat_quality_notes(
        contributions: Dict[str, float],
        adjustments:   Dict,
    ) -> List[str]:
        notes: List[str] = []

        omega3_contrib = contributions.get("omega3", 0.0)
        if omega3_contrib > 10:
            ratio_val = adjustments.get("omega6_omega3_ratio")
            if ratio_val is not None and float(ratio_val) > 4.0:
                notes.append(
                    f"【脂肪品質】此食品含有 Omega-3 脂肪酸，但 Omega-6:Omega-3 比例為 "
                    f"{ratio_val:.1f}:1（理想 < 4:1），建議搭配富含 EPA/DHA 的食物。"
                )
            else:
                notes.append("【脂肪品質】此食品富含 Omega-3 脂肪酸，有助於抗發炎與心血管健康。")
 
        if contributions.get("omega6_omega3_ratio", 0.0) < -5:
            ratio_val = adjustments.get("omega6_omega3_ratio")
            if ratio_val is not None:
                notes.append(
                    f"【脂肪比例警示】Omega-6:Omega-3 比例達 {ratio_val:.1f}:1，"
                    "長期攝取可能促進慢性發炎，建議增加富含 EPA/DHA 的食物。"
                )
 
        return notes

    @staticmethod
    def absorption_notes(adjustments: Dict) -> List[str]:
        notes: List[str] = []

        vc_synergy = adjustments.get("vc_iron_synergy")
        if vc_synergy is not None and float(vc_synergy) > 5:
            notes.append(
                f"【吸收加成】此食品的維生素C（{vc_synergy:.0f}mg/100g）"
                "有助於提升鐵的吸收率（可增加 30–100%），尤其適合植物性飲食者。"
            )
 
        ca_zn = adjustments.get("ca_zn_antagonism")
        if ca_zn is not None and float(ca_zn) > 0.5:
            notes.append(
                "【吸收競爭】此食品鈣含量較高，可能略微降低鋅的吸收效率，"
                "長期以此為主食時可注意鋅的攝取來源多樣化。"
            )
 
        bio_keys = [k for k in adjustments if k.startswith("bio_")]
        if bio_keys:
            affected    = [k.replace("bio_", "") for k in bio_keys]
            affected_zh = "、".join(_NUTRIENT_ZH.get(n, n) for n in affected)
            notes.append(
                f"【生物利用率校正】{affected_zh} 已依食物類別調整吸收率，"
                "植物性來源的礦物質實際可用量低於標示值。"
            )
 
        if "refined_starch_penalty" in adjustments:
            notes.append("【升糖提示】此食品含有較多精製澱粉，升糖指數效應已納入計算。")
 
        return notes
