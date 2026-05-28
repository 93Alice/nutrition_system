from __future__ import annotations
from dataclasses import dataclass, field
from typing import FrozenSet, List, Tuple

# 食品品質政策：對推薦清單進行最終品質審核
# 兩種管控層級：
#
# ① 硬性黑名單（HARD_BLOCKLIST）：
#    絕對不推薦的食品，原因包括：
#    - 保育物種（鯊魚翅 f0_1052 → CITES 附錄 II，不應推薦消費）
#    - 特殊食材（鯔魚卵加工品 → 僅供特定料理使用，不適合一般飲食建議）
#    硬性封鎖優先於評分，無論評分多高都不推薦

HARD_BLOCKLIST: FrozenSet[str] = frozenset({
    "f0_1276",   # 油魚卵（加工）
    "f0_1220",   # 鱗網帶鰆切片
    "f0_1105",   # 鱗網帶鰆（含皮）

    "f0_1196",   # 鯔魚卵(加工)
    "f0_1197",   # 鯔魚卵(加工) 其他取樣年份
    "f0_2219",   # 鯔魚卵(加工)(2022年取樣)

    "f0_1135",   # 雙髻鯊
    "f0_1009",   # 雙髻鯊腹肉
    "f0_1190",   # 鯊魚切片
    "f0_1052",   # 鯊魚翅（CITES 附錄 II 保育物種）
    "f0_1145",   # 鯊魚皮
    "f0_2125",   # 鯊魚煙（加工）
})



MIN_RECOMMENDED_SCORE: float = 1.0


INCOMPLETE_PROTEIN_POST_WORKOUT_BLOCK_KEYWORDS: FrozenSet[str] = frozenset({
    "麵筋",   # 小麥麩質蛋白，離胺酸嚴重不足（Chemical Score ≈ 30）
    "麵腸",   # 麵筋加工品
    "烤麩",   # 麵筋加工品（上海風格）
    "豆輪",   # 麵筋類加工品
})

INCOMPLETE_PROTEIN_POST_WORKOUT_BLOCK_CODES: FrozenSet[str] = frozenset({
    "f0_37",   # 麵筋(未調味)
})


@dataclass(frozen=True)
class SoftWarnRule:
    reason_zh:         str
    integration_codes: FrozenSet[str]
    name_keywords:     FrozenSet[str]

    def matches(self, integration_code: str, sample_name_zh: str) -> bool:
        if integration_code in self.integration_codes:
            return True
        return any(kw in sample_name_zh for kw in self.name_keywords)

# ② 軟性警告（SOFT_WARN_RULES）：
#    推薦但附加說明的情況：
#    - 奇亞子、亞麻仁籽：高蛋白但每次建議食用量僅 10–20g，非主力蛋白質來源
#    - 麵筋：不完全蛋白質，缺乏離胺酸，需搭配豆類互補
#    - 奶粉：濃縮形態，每 100g 帳面數值需溶水後才等同牛奶

# ③ 運動後特殊封鎖（is_post_workout=True 時）：
#    麵筋類食品在運動後情境中直接封鎖
#    原因：缺乏離胺酸導致無法有效觸發 mTORC1 介導的 MPS（肌肉蛋白質合成）
#    此設計基於：Churchward-Venne et al. J Physiol 2012

# MIN_RECOMMENDED_SCORE = 1.0：評分極低（< 1 分）的食品直接封鎖
# 這是安全閾值，避免評分引擎出現異常時推薦危害食品

SOFT_WARN_RULES: Tuple[SoftWarnRule, ...] = (
    SoftWarnRule(
        reason_zh=(
            "ℹ 奇亞子、亞麻仁籽每次典型食用量僅 10–20g（約 1–2 湯匙），"
            "並非主力蛋白質來源；高脂肪與極高纖維使其不適合大量攝取。"
            "適合少量加入飲品或沙拉以補充 Omega-3。"
        ),
        integration_codes=frozenset({"f0_2018", "f0_2020", "f0_2109"}),
        name_keywords=frozenset({"亞麻仁籽", "亞麻仁籽粉", "奇亞子", "奇亞籽"}),
    ),
    SoftWarnRule(
        reason_zh=(
            "ℹ 麵筋屬不完全蛋白質，缺乏必需胺基酸離胺酸（Lysine），"
            "生物利用率遠低於大豆蛋白或動物性蛋白。"
            "建議搭配豆類（如黃豆、毛豆）以達成胺基酸互補。"
        ),
        integration_codes=frozenset({"f0_37"}),
        name_keywords=frozenset({"麵筋"}),
    ),
    SoftWarnRule(
        reason_zh=(
            "ℹ 奶粉為濃縮乾燥形態，每 100g 的帳面數值需溶於 700–800ml 水後才等同牛奶。"
            "實際攝取一杯牛奶（240ml）約等於 30g 奶粉，蛋白質約 8–11g。"
            "若目標是補充蛋白質，直接飲用鮮乳或選擇雞蛋、雞胸肉等更直覺。"
        ),
        integration_codes=frozenset(),
        name_keywords=frozenset({"奶粉", "羊奶粉"}),
    ),
)


POST_WORKOUT_HIGH_FIBER_THRESHOLD_G: float = 3.0

POST_WORKOUT_HIGH_FIBER_WARNING: str = (
    "ℹ 此食品膳食纖維含量相對較高，"
    "可能略為延緩消化與蛋白質吸收速度。"
    "若需在運動後快速補充蛋白質，"
    "可優先選擇同清單中纖維更低的食品。"
)


@dataclass
class FoodQualityVerdict:
    should_block:                   bool      = False
    block_reason:                   str       = ""
    soft_warnings:                  List[str] = field(default_factory=list)
    is_high_fiber_for_post_workout: bool      = False


def audit_food(
    integration_code:     str,
    sample_name_zh:       str,
    score:                float = 100.0,
    fiber_g_per_100g:     float = 0.0,
    context_post_workout: bool  = False,
) -> FoodQualityVerdict:
    verdict = FoodQualityVerdict()

    if integration_code in HARD_BLOCKLIST:
        verdict.should_block = True
        verdict.block_reason = f"HARD_BLOCKLIST: {integration_code}"
        return verdict

    if score < MIN_RECOMMENDED_SCORE:
        verdict.should_block = True
        verdict.block_reason = (
            f"SCORE_BLOCK: {sample_name_zh}（{integration_code}）"
            f" 最終評分 {score:.1f} < 閾值 {MIN_RECOMMENDED_SCORE}，整體不宜推薦"
        )
        return verdict

    if context_post_workout:
        is_incomplete_code = integration_code in INCOMPLETE_PROTEIN_POST_WORKOUT_BLOCK_CODES
        is_incomplete_name = any(
            kw in sample_name_zh for kw in INCOMPLETE_PROTEIN_POST_WORKOUT_BLOCK_KEYWORDS
        )
        if is_incomplete_code or is_incomplete_name:
            verdict.should_block = True
            verdict.block_reason = (
                f"POST_WORKOUT_INCOMPLETE_PROTEIN: {sample_name_zh} "
                "不完全蛋白質，不適合運動後補充（缺乏離胺酸，無法有效啟動 MPS）"
            )
            return verdict

    for rule in SOFT_WARN_RULES:
        if rule.matches(integration_code, sample_name_zh):
            verdict.soft_warnings.append(rule.reason_zh)

    if context_post_workout and fiber_g_per_100g >= POST_WORKOUT_HIGH_FIBER_THRESHOLD_G:
        verdict.is_high_fiber_for_post_workout = True
        verdict.soft_warnings.append(POST_WORKOUT_HIGH_FIBER_WARNING)

    return verdict


def filter_and_annotate(
    items:                List,
    context_post_workout: bool = False,
) -> Tuple[List, List[str]]:
    """
    對推薦候選清單執行品質稽核，回傳過濾後的清單與全域警告訊息。

    Args:
        items:                推薦候選清單（需有 integration_code, name_zh, score, fiber 屬性）
        context_post_workout: 是否為運動後補充情境

    Returns:
        (filtered_items, global_warnings)
        - filtered_items:  通過稽核的食品清單
        - global_warnings: 所有觸發的軟性警告（去重）
    """
    filtered:        List      = []
    global_warnings: List[str] = []
    seen_warnings:   set[str]  = set()

    for item in items:
        code  = getattr(item, "integration_code", "")
        name  = getattr(item, "name_zh", "")
        score = getattr(item, "score", 100.0)
        fiber = getattr(item, "fiber", 0.0)

        verdict = audit_food(
            integration_code=code,
            sample_name_zh=name,
            score=score,
            fiber_g_per_100g=fiber,
            context_post_workout=context_post_workout,
        )

        if verdict.should_block:
            continue

        for warn in verdict.soft_warnings:
            if warn not in seen_warnings:
                global_warnings.append(warn)
                seen_warnings.add(warn)

        filtered.append(item)

    return filtered, global_warnings