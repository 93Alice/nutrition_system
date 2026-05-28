from __future__ import annotations
from typing import Any, Dict, List, Optional
from app.application.dtos.recommendation_result import WarningResult


_TRANS_FAT_RED_PCT = 30.0    # > 30% MRV → 警示（= 0.6g/100g）
_SODIUM_EXTREME_PCT = 60.0   # > 60% MRV → 嚴重警示（= 1200mg/100g）


class WarningBuilder:

    @staticmethod
    def build(
        contributions:    Dict[str, float],
        adjustments:      Dict[str, Any],
        metadata:         Any,
        nutrient_pcts:    Optional[Dict[str, float]] = None,
    ) -> List[WarningResult]:
        warnings: List[WarningResult] = []

        WarningBuilder._check_trans_fat(warnings, nutrient_pcts, contributions)
        WarningBuilder._check_nova(warnings, metadata)
        WarningBuilder._check_glycemic_load(warnings, metadata)
        WarningBuilder._check_extreme_sodium(warnings, nutrient_pcts)

        return warnings


    @staticmethod
    def _check_trans_fat(
        warnings:      List[WarningResult],
        nutrient_pcts: Optional[Dict[str, float]],
        contributions: Dict[str, float],
    ) -> None:
        triggered = False

        if nutrient_pcts is not None:
            triggered = nutrient_pcts.get("trans_fat", 0.0) >= _TRANS_FAT_RED_PCT
        else:
            triggered = contributions.get("trans_fat", 0.0) < -5

        if triggered:
            warnings.append(WarningResult(
                level="danger",
                message=(
                    "此食品含有反式脂肪，WHO 建議每日攝取量不超過 2g。"
                    "反式脂肪會升高 LDL 並降低 HDL，無安全攝取下限，建議限制食用頻率。"
                ),
            ))

    @staticmethod
    def _check_nova(
        warnings: List[WarningResult],
        metadata: Any,
    ) -> None:
        nova_level = getattr(metadata, "nova_level", None)
        if nova_level == 4:
            warnings.append(WarningResult(
                level="warning",
                message=(
                    "此食品屬 NOVA 4 超加工食品，製造過程加入多種工業添加物。"
                    "研究顯示長期頻繁食用與代謝症候群、心血管疾病及部分癌症風險上升有關，"
                    "建議不以此作為日常主食。"
                ),
            ))

    @staticmethod
    def _check_glycemic_load(
        warnings: List[WarningResult],
        metadata: Any,
    ) -> None:
        gl_value = getattr(metadata, "gl_value", None)
        if gl_value is not None and gl_value > 20:
            warnings.append(WarningResult(
                level="warning",
                message=(
                    f"高升糖負荷（GL ≈ {gl_value:.0f}），"
                    "餐後血糖上升幅度較大。"
                    "糖尿病、胰島素阻抗或積極管理血糖的族群需特別注意份量控制。"
                ),
            ))

    @staticmethod
    def _check_extreme_sodium(
        warnings:      List[WarningResult],
        nutrient_pcts: Optional[Dict[str, float]],
    ) -> None:
        if nutrient_pcts is None:
            return
        if nutrient_pcts.get("sodium", 0.0) >= _SODIUM_EXTREME_PCT:
            warnings.append(WarningResult(
                level="danger",
                message=(
                    "鈉含量嚴重超標（每 100g 超過每日建議攝取量的 60%）。"
                    "高血壓、慢性腎臟病或心血管疾病患者請諮詢醫師或營養師後再食用。"
                ),
            ))