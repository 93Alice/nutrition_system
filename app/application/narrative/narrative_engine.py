from __future__ import annotations
from typing import Any, Dict, List, Optional, Tuple
from app.engines.configs.gi_reference import GIReference
from app.engines.configs.population_profile import PopulationProfile

# 敘事引擎：生成面向一般消費者的自然語言說明段落
# 設計原則：從最重要的資訊開始，逐步深入細節
#
# 說明段落結構：
#   paragraph[0] → Opener（開場，說明整體評分與最大特色）
#     例：「『雞胸肉』整體營養評分為 88 分，屬於優質食品。
#           它富含蛋白質、鋅，整體營養密度高，適合納入日常飲食。」
#
#   paragraph[1] → 正向優勢說明（最多 3 種加分項目）
#     例：「在營養優勢方面，蛋白質表現最為突出，有助於肌肉合成與修復；
#           鋅同樣不錯，支持免疫功能與傷口癒合。」
#
#   paragraph[2] → 需注意事項（最多 2 種扣分項目）
#     例：「需要留意的是，飽和脂肪長期過量與 LDL 膽固醇升高有關；
#           建議選擇低脂烹調方式，並搭配富含不飽和脂肪的食物。」
#
#   paragraph[3+] → 特殊說明段落（視情況生成）：
#     - 維生素 C-鐵協同說明
#     - 生物利用率校正說明
#     - NOVA 超加工食品說明
#     - 升糖負荷說明
#     - 天然糖折扣說明
#     - Omega-6:3 比例說明
#     - 蛋白質品質（胺基酸評分）說明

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


_BENEFIT_SHORT: Dict[str, str] = {
    "protein":         "有助於肌肉合成與修復",
    "fiber":           "促進腸道健康、延緩血糖上升",
    "vitamin_a":       "有益視力與免疫功能",
    "vitamin_c":       "抗氧化並促進鐵質吸收",
    "calcium":         "維持骨骼與牙齒健康",
    "iron":            "幫助攜氧、預防缺鐵性貧血",
    "potassium":       "有助調節血壓",
    "magnesium":       "參與超過 300 種酵素反應",
    "vitamin_d":       "促進鈣質吸收與骨骼健康",
    "folate":          "對細胞分裂與孕期尤為關鍵",
    "zinc":            "支持免疫功能與傷口癒合",
    "omega3":          "有助抗發炎與心血管健康",
    "mufa_quality":    "符合地中海飲食的脂肪品質",
    "vc_iron_synergy": "維生素 C 顯著提升鐵的吸收率",
    "protein_quality": "必需胺基酸組成完整",
}

_CONCERN_SHORT: Dict[str, str] = {
    "saturated_fat":          "長期過量與 LDL 膽固醇升高有關",
    "sodium":                 "過量攝取與高血壓風險相關",
    "sugar":                  "可能影響血糖穩定與體重管理",
    "trans_fat":              "WHO 建議每日不超過 2g",
    "cholesterol":            "心血管高風險族群需注意",
    "nova_processing":        "含工業添加物，建議控制頻率",
    "refined_starch_penalty": "升糖效應較快",
    "glycemic_load":          "建議搭配蛋白質或脂肪緩衝血糖波動",
    "omega6_omega3_ratio":    "比例失衡可能促進慢性發炎",
    "satiety_penalty":        "飽足感較低，容易攝取過量",
}


def _score_tier(score: float) -> str:
    if score >= 80:
        return "excellent"
    if score >= 60:
        return "good"
    if score >= 40:
        return "fair"
    return "poor"



class NarrativeEngine:

    @classmethod
    def generate(
        cls,
        score:         float,
        contributions: Dict[str, float],
        adjustments:   Dict[str, Any],
        metadata:      Any,
        food_name:     str = "",
        category:      str = "",
        population:    str = "",
    ) -> List[str]:
        tier      = _score_tier(score)
        positives = cls._top_positives(contributions)
        negatives = cls._top_negatives(contributions)

        paragraphs: List[str] = []

        paragraphs.append(
            cls._opener(score, tier, food_name, category, positives, negatives)
        )

        pos_para = cls._positive_body(tier, positives, contributions)
        if pos_para:
            paragraphs.append(pos_para)

        neg_para = cls._negative_body(tier, negatives, contributions, adjustments, metadata)
        if neg_para:
            paragraphs.append(neg_para)

        special_paras = cls._special_body(adjustments, metadata, contributions)
        paragraphs.extend(special_paras)

        pop_note = cls._population_note(population)
        if pop_note:
            paragraphs.append(pop_note)

        return paragraphs

    @classmethod
    def _opener(
        cls,
        score:     float,
        tier:      str,
        food_name: str,
        category:  str,
        positives: List[Tuple[str, float]],
        negatives: List[Tuple[str, float]],
    ) -> str:
        name_part = f"「{food_name}」" if food_name else "此食品"
        score_int = round(score)

        tier_desc = {
            "excellent": f"{name_part}整體營養評分為 {score_int} 分，屬於優質食品。",
            "good":      f"{name_part}整體營養評分為 {score_int} 分，整體營養均衡。",
            "fair":      f"{name_part}整體營養評分為 {score_int} 分，營養表現普通。",
            "poor":      f"{name_part}整體營養評分為 {score_int} 分，營養密度偏低。",
        }[tier]

        context = cls._context_sentence(tier, positives, negatives, category)
        return f"{tier_desc}{context}"

    @staticmethod
    def _context_sentence(
        tier:      str,
        positives: List[Tuple[str, float]],
        negatives: List[Tuple[str, float]],
        category:  str,
    ) -> str:
        if tier in ("excellent", "good") and positives:
            top_keys  = [k for k, _ in positives[:2]]
            top_zh    = [_NUTRIENT_ZH.get(k, k) for k in top_keys]
            benefits  = "、".join(top_zh)

            if tier == "excellent":
                return (
                    f"它富含{benefits}，"
                    "整體營養密度高，適合納入日常飲食。"
                )
            else:
                concern_part = ""
                if negatives:
                    top_neg_key = negatives[0][0]
                    concern_part = (
                        f"不過{_NUTRIENT_ZH.get(top_neg_key, top_neg_key)}"
                        "含量需留意，建議控制每次食用份量。"
                    )
                return (
                    f"它提供不錯的{benefits}，"
                    f"可作為日常飲食的一部分。{concern_part}"
                )

        if tier == "fair":
            if negatives:
                top_neg_keys = [k for k, _ in negatives[:2]]
                concern_zh   = "、".join(_NUTRIENT_ZH.get(k, k) for k in top_neg_keys)
                return (
                    f"主要受{concern_zh}含量偏高影響，"
                    "建議搭配蔬菜或原型食物，避免單一依賴。"
                )
            return "建議搭配高營養密度食物一同攝取。"

        if negatives:
            top_neg_keys = [k for k, _ in negatives[:2]]
            concern_zh   = "、".join(_NUTRIENT_ZH.get(k, k) for k in top_neg_keys)
            return (
                f"高{concern_zh}的組合使其對日常飲食的貢獻有限，"
                "建議降低食用頻率並多以原型食物取代。"
            )
        return "建議降低食用頻率，多以原型食物取代。"

    @staticmethod
    def _positive_body(
        tier:      str,
        positives: List[Tuple[str, float]],
        contributions: Dict[str, float],
    ) -> Optional[str]:
        if not positives:
            return None

        top3 = positives[:3]

        if len(top3) == 1:
            key, _ = top3[0]
            zh  = _NUTRIENT_ZH.get(key, key)
            tip = _BENEFIT_SHORT.get(key, f"{zh}表現良好")
            return f"在營養優勢方面，{zh}最為突出，{tip}。"

        # 2–3 個：第一個用「最為突出」，後續用「也」銜接
        parts = []
        for i, (key, _) in enumerate(top3):
            zh  = _NUTRIENT_ZH.get(key, key)
            tip = _BENEFIT_SHORT.get(key, f"{zh}表現良好")
            if i == 0:
                parts.append(f"{zh}表現最為突出，{tip}")
            elif i == 1:
                parts.append(f"{zh}同樣不錯，{tip}")
            else:
                parts.append(f"{zh}的含量也值得一提，{tip}")

        body = "；".join(parts) + "。"
        return f"在營養優勢方面，{body}"

    @staticmethod
    def _negative_body(
        tier:          str,
        negatives:     List[Tuple[str, float]],
        contributions: Dict[str, float],
        adjustments:   Dict[str, Any],
        metadata:      Any,
    ) -> Optional[str]:
        if not negatives:
            return None

        top2     = negatives[:2]
        concern_parts = []
        for key, score_val in top2:
            zh  = _NUTRIENT_ZH.get(key, key)
            tip = _CONCERN_SHORT.get(key, f"{zh}含量偏高需注意")
            concern_parts.append(f"{zh}{tip}")

        concern_str = "；".join(concern_parts) + "。"
        advice      = _NarrativeAdvice.for_concerns([k for k, _ in top2], tier)

        return f"需要留意的是，{concern_str}{advice}"

    @staticmethod
    def _special_body(
        adjustments: Dict[str, Any],
        metadata:    Any,
        contributions: Dict[str, float],
    ) -> List[str]:
        paras: List[str] = []

        vc_mg = adjustments.get("vc_iron_synergy")
        if vc_mg is not None and float(vc_mg) > 0:
            paras.append(
                f"此食品的維生素 C（{float(vc_mg):.0f} mg/100g）"
                "能顯著提升鐵質的吸收效率——研究顯示，"
                "同餐攝取維生素 C 可使非血基質鐵吸收率提升 30% 至 100%，"
                "對植物性飲食或有輕度貧血困擾者尤為有益。"
            )

        ca_zn = adjustments.get("ca_zn_antagonism")
        if ca_zn is not None and float(ca_zn) > 0.5:
            paras.append(
                "此食品鈣含量較高，鈣與鋅在腸道吸收時會競爭相同的載體蛋白，"
                "長期以此為主要鋅來源時，建議同時補充多樣化的含鋅食物"
                "（如南瓜子、牡蠣、瘦肉）。"
            )

        bio_keys = [k for k in adjustments if k.startswith("bio_")]
        if bio_keys:
            affected_zh = "、".join(
                _NUTRIENT_ZH.get(k.replace("bio_", ""), k.replace("bio_", ""))
                for k in bio_keys
            )
            paras.append(
                f"標示的{affected_zh}含量已依食品類別校正生物利用率："
                "植物性食品中的礦物質受植酸或草酸抑制，"
                "實際可被人體吸收的比例低於標示數值，評分已反映此差異。"
            )

        nova_level = getattr(metadata, "nova_level", None)
        if nova_level == 4:
            paras.append(
                "此食品屬於 NOVA 4 級超加工食品，"
                "在製造過程中加入了多種工業添加物（如乳化劑、香精、保存劑）。"
                "長期頻繁食用超加工食品與代謝症候群、心血管疾病風險升高有關，"
                "建議不以此作為日常飲食主力。"
            )
        elif nova_level == 3:
            paras.append(
                "此食品屬於 NOVA 3 級加工食品，"
                "在原型食材基礎上添加了鹽、糖或油脂以延長保存期限。"
                "成分仍可辨識，適量食用尚可，但需留意整體鹽糖攝取量。"
            )

        gl_value = getattr(metadata, "gl_value", None)
        if gl_value is not None:
            gl_category = GIReference.classify_gl(gl_value)
            if gl_category == "high":
                paras.append(
                    f"估算升糖負荷（GL）約為 {gl_value:.1f}，屬高升糖負荷食品。"
                    "建議搭配蛋白質、健康脂肪或蔬菜一起食用，"
                    "以減緩飯後血糖上升的幅度；糖尿病或血糖管理族群請特別注意份量控制。"
                )
            elif gl_category == "medium":
                paras.append(
                    f"估算升糖負荷（GL）約為 {gl_value:.1f}，屬中等升糖負荷。"
                    "搭配富含纖維的蔬菜或適量蛋白質食用，可進一步穩定血糖反應。"
                )

        natural_discount = adjustments.get("natural_sugar_discount")
        if natural_discount is not None:
            discount_pct = round((1 - float(natural_discount)) * 100)
            paras.append(
                f"此食品的糖分屬天然來源，"
                f"搭配其自身的膳食纖維可延緩糖分吸收速度，"
                f"評分已依此特性折減 {discount_pct}% 的糖分懲罰。"
            )

        omega_ratio = adjustments.get("omega6_omega3_ratio")
        if omega_ratio is not None and float(omega_ratio) > 4.0:
            paras.append(
                f"此食品的 Omega-6 與 Omega-3 比例約為 {float(omega_ratio):.1f}:1，"
                "超過理想上限（4:1）。現代飲食普遍 Omega-6 過剩，"
                "建議增加富含 EPA/DHA 的海鮮（如鯖魚、沙丁魚）來平衡比例，"
                "有助於降低慢性發炎風險。"
            )

        pq = getattr(metadata, "protein_quality", None)
        if pq is not None and float(pq) > 0:
            pq_f = float(pq)
            if pq_f >= 90:
                paras.append(
                    f"胺基酸評分達 {pq_f:.0f}/100，"
                    "必需胺基酸組成完整，蛋白質生物利用率媲美動物性蛋白，"
                    "是優質蛋白質的良好來源。"
                )
            elif pq_f >= 60:
                paras.append(
                    f"胺基酸評分為 {pq_f:.0f}/100，蛋白質品質中等。"
                    "可透過與互補食品搭配（如豆類配穀物）來補足限制胺基酸，"
                    "提升整體蛋白質利用效率。"
                )
            else:
                paras.append(
                    f"胺基酸評分為 {pq_f:.0f}/100，部分必需胺基酸含量不足。"
                    "建議搭配高品質蛋白質食品（如蛋、魚、豆腐）一同食用。"
                )

        return paras

    @staticmethod
    def _population_note(population: str) -> Optional[str]:
        if not population or population == "一般成人":
            return None

        strategy = PopulationProfile.resolve(population)

        excluded_zh = [
            _NUTRIENT_ZH.get(n, n)
            for n, spec in strategy.overrides.items()
            if spec.dv is None
        ]
        boosted_zh = [
            _NUTRIENT_ZH.get(n, n)
            for n, spec in strategy.overrides.items()
            if spec.dv is not None and spec.weight > 1.0
        ]

        parts: List[str] = [f"以上分析已依「{population}」族群需求調整。"]

        if excluded_zh:
            parts.append(
                f"由於此族群需限制{'、'.join(excluded_zh)}攝取，"
                "相關項目已從正向評分中移除，不計入加分。"
            )
        if boosted_zh:
            parts.append(
                f"{'、'.join(boosted_zh)}對此族群格外重要，"
                "評分中已給予較高的權重。"
            )

        return " ".join(parts)


    @staticmethod
    def _top_positives(
        contributions: Dict[str, float],
        n: int = 3,
    ) -> List[Tuple[str, float]]:
        return sorted(
            [(k, v) for k, v in contributions.items() if v > 0],
            key=lambda x: x[1],
            reverse=True,
        )[:n]

    @staticmethod
    def _top_negatives(
        contributions: Dict[str, float],
        n: int = 2,
    ) -> List[Tuple[str, float]]:
        return sorted(
            [(k, v) for k, v in contributions.items() if v < 0],
            key=lambda x: x[1],
        )[:n]



class _NarrativeAdvice:
    _CONCERN_ADVICE: Dict[str, str] = {
        "sodium": (
            "建議搭配鉀含量豐富的蔬菜（如地瓜葉、菠菜、香蕉）"
            "來協助電解質平衡，高血壓族群應特別控制每日總攝取量。"
        ),
        "sugar": (
            "建議控制每次食用份量，並避免同餐再攝取其他含糖食品。"
        ),
        "saturated_fat": (
            "建議選擇低脂烹調方式，並增加富含不飽和脂肪酸的食物（如橄欖油、堅果）來平衡脂肪品質。"
        ),
        "trans_fat": (
            "建議盡量減少食用頻率，選擇使用液態植物油而非氫化油的替代品。"
        ),
        "nova_processing": (
            "建議以此作為偶爾享用的食品，日常飲食以原型食物為主。"
        ),
        "glycemic_load": (
            "建議搭配富含纖維的蔬菜或適量蛋白質食用，以減緩血糖波動。"
        ),
        "refined_starch_penalty": (
            "建議選擇全穀版本（如糙米、全麥）取代精製澱粉。"
        ),
    }

    _DEFAULT_ADVICE: Dict[str, str] = {
        "excellent": "整體而言，適量食用有益日常健康。",
        "good":      "整體均衡，適量食用無需過度顧慮。",
        "fair":      "建議搭配多樣化的蔬菜與原型食物，以彌補不足。",
        "poor":      "建議降低食用頻率，優先選擇營養密度更高的替代品。",
    }

    @classmethod
    def for_concerns(cls, concern_keys: List[str], tier: str) -> str:
        for key in concern_keys:
            advice = cls._CONCERN_ADVICE.get(key)
            if advice:
                return advice
        return cls._DEFAULT_ADVICE.get(tier, "")