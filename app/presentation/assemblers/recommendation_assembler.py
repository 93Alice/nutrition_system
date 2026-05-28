from __future__ import annotations
from typing import List, Optional
from app.application.dtos.recommendation_result import (
    ContributionResult,
    NutrientResult,
    RecommendationResult,
    WarningResult,
)
from app.api.schemas.recommendation_schema import (
    BadgeSchema,
    ContributionSchema,
    NutrientHighlightSchema,
    NutrientSchema,
    RecommendationSchema,
    ScoreSchema,
    WarningSchema,
)
from app.api.contract import (
    ScoreGrade,
    ContributionDirection,
    WarningLevel,
    WarningCode,
    ProcessingLevel,
    GlycemicLoadCategory,
    ProteinQualityTier,
)


_GRADE_TO_CONTRACT: dict[str, str] = {
    "A": ScoreGrade.EXCELLENT,
    "B": ScoreGrade.GOOD,
    "C": ScoreGrade.FAIR,
    "D": ScoreGrade.POOR,
    "E": ScoreGrade.UNSAFE,
}

_NOVA_TO_PROCESSING_LEVEL: dict[int, str] = {
    1: ProcessingLevel.UNPROCESSED,
    2: ProcessingLevel.CULINARY_INGREDIENT,
    3: ProcessingLevel.PROCESSED,
    4: ProcessingLevel.ULTRA_PROCESSED,
}

_NOVA_DESCRIPTION: dict[int, str] = {
    1: "新鮮食材，未經工業加工或僅有乾燥、冷凍、切割等物理處理",
    2: "由原型食材提取的食材（油、糖、鹽、麵粉），單獨食用量少",
    3: "在原型食材基礎上加入鹽、糖、油脂等保存，成分仍可辨識",
    4: "工業化配方生產，含多種添加物，鮮少含有完整食材",
}

_WARNING_LEVEL_MAP: dict[str, str] = {
    "safe_flag": WarningLevel.CRITICAL,
    "danger":    WarningLevel.HIGH,
    "warning":   WarningLevel.MEDIUM,
}

_HIGHLIGHT_SPEC: dict[str, list[str]] = {
    "calories": ["修正熱量", "熱量"],
    "protein":  ["粗蛋白"],
    "fiber":    ["膳食纖維"],
    "sodium":   ["鈉"],
}



class RecommendationAssembler:

    @classmethod
    def assemble(cls, result: RecommendationResult) -> RecommendationSchema:
        return RecommendationSchema(
            integration_code=result.integration_code,
            sample_name_zh=result.sample_name_zh,
            category_name=result.category_name,
            score=cls._build_score(result),
            badges=cls._build_badges(result),
            highlights=cls._build_highlights(result.core_nutrients),
            warnings=cls._build_warnings(result.warnings),
            explanations=list(result.explanations),
            analysis_notes=list(result.analysis_notes),
            contributions=cls._build_contributions(result.contributions),
            core_nutrients=cls._build_nutrients(result.core_nutrients),
        )


    @classmethod
    def _build_score(cls, result: RecommendationResult) -> ScoreSchema:
        grade = _GRADE_TO_CONTRACT.get(result.grade, ScoreGrade.POOR)
        return ScoreSchema(
            raw_value=result.nutrition_score,
            grade=grade,
            risk_level=result.risk_level,
        )

    @classmethod
    def _build_badges(cls, result: RecommendationResult) -> List[BadgeSchema]:
        badges: List[BadgeSchema] = []

        if result.nova_level is not None:
            badge = cls._nova_badge(result.nova_level)
            if badge:
                badges.append(badge)

        if result.gl_value is not None:
            badge = cls._gl_badge(result.gl_value, result.gi_estimate)
            if badge:
                badges.append(badge)

        if result.protein_quality is not None and result.protein_quality > 0:
            badge = cls._protein_quality_badge(result.protein_quality)
            if badge:
                badges.append(badge)

        return badges

    @staticmethod
    def _nova_badge(nova_level: int) -> Optional[BadgeSchema]:
        processing_level = _NOVA_TO_PROCESSING_LEVEL.get(nova_level)
        if not processing_level:
            return None
        return BadgeSchema(
            type="nova",
            semantic_value=processing_level,
            display_code=f"NOVA {nova_level}",
            description=_NOVA_DESCRIPTION.get(nova_level, ""),
        )

    @staticmethod
    def _gl_badge(gl_value: float, gi_estimate: Optional[float]) -> Optional[BadgeSchema]:
        if gl_value < 10:
            category = GlycemicLoadCategory.LOW
        elif gl_value <= 20:
            category = GlycemicLoadCategory.MEDIUM
        else:
            category = GlycemicLoadCategory.HIGH

        gi_note = f" 估算 GI ≈ {gi_estimate:.0f}。" if gi_estimate is not None else ""
        _note = "（依食品類別與纖維含量估算，僅供參考）"
        _GL_DESC = {
            GlycemicLoadCategory.LOW:    f"升糖負荷估算低（GL < 10），對血糖波動影響小。{gi_note}{_note}",
            GlycemicLoadCategory.MEDIUM: f"升糖負荷估算中等（GL 10–20），糖尿病族群需注意份量。{gi_note}{_note}",
            GlycemicLoadCategory.HIGH:   f"升糖負荷估算高（GL > 20），建議搭配蛋白質或脂肪減緩血糖波動。{gi_note}{_note}",
        }
        return BadgeSchema(
            type="glycemic_load",
            semantic_value=category,
            display_code=f"GL {gl_value:.1f}",
            description=_GL_DESC[category],
        )

    @staticmethod
    def _protein_quality_badge(protein_quality: float) -> Optional[BadgeSchema]:
        if protein_quality >= 90:
            tier        = ProteinQualityTier.HIGH
            description = "必需胺基酸組成完整，屬於高品質蛋白質來源（媲美動物性蛋白）。"
        elif protein_quality >= 60:
            tier        = ProteinQualityTier.MEDIUM
            description = "蛋白質品質中等，可搭配互補食品（如豆 + 穀物）提升整體品質。"
        else:
            tier        = ProteinQualityTier.LOW
            description = "部分必需胺基酸不足，建議與高品質蛋白質食品搭配食用。"

        return BadgeSchema(
            type="protein_quality",
            semantic_value=tier,
            display_code=f"PQ {round(protein_quality)}/100",
            description=description,
        )

    @classmethod
    def _build_highlights(
        cls,
        nutrients: List[NutrientResult],
    ) -> List[NutrientHighlightSchema]:
        lookup: dict[str, NutrientResult] = {n.name: n for n in nutrients}
        result: List[NutrientHighlightSchema] = []

        for key, fda_names in _HIGHLIGHT_SPEC.items():
            found: Optional[NutrientResult] = None
            for name in fda_names:
                if name in lookup:
                    found = lookup[name]
                    break

            numeric_value: Optional[float] = None
            unit: Optional[str] = None
            if found is not None:
                try:
                    numeric_value = float(found.value)
                except (ValueError, TypeError):
                    numeric_value = None
                unit = found.unit or None

            result.append(NutrientHighlightSchema(
                key=key,
                numeric_value=numeric_value,
                unit=unit,
            ))

        return result

    @classmethod
    def _build_warnings(cls, warnings: List[WarningResult]) -> List[WarningSchema]:
        return [
            WarningSchema(
                level=_WARNING_LEVEL_MAP.get(w.level, WarningLevel.MEDIUM),
                warning_code=cls._resolve_warning_code(w.level, w.message),
                message=w.message,
            )
            for w in warnings
        ]

    @staticmethod
    def _resolve_warning_code(dto_level: str, message: str) -> str:
        if dto_level == "safe_flag":
            return WarningCode.ALLERGEN_DETECTED
        if "反式脂肪" in message:
            return WarningCode.TRANS_FAT_DETECTED
        if "NOVA 4" in message or "超加工" in message:
            return WarningCode.ULTRA_PROCESSED
        if "升糖負荷" in message:
            return WarningCode.HIGH_GLYCEMIC_LOAD
        if "鈉" in message and ("嚴重" in message or "60%" in message):
            return WarningCode.EXTREME_SODIUM
        return WarningCode.GENERAL_WARNING

    @classmethod
    def _build_contributions(
        cls,
        contributions: List[ContributionResult],
    ) -> List[ContributionSchema]:
        return [
            ContributionSchema(
                nutrient_key=c.key,
                name_zh=c.name_zh,
                score=round(abs(c.score), 2),
                direction=(
                    ContributionDirection.POSITIVE
                    if c.direction == "positive"
                    else ContributionDirection.NEGATIVE
                ),
                description=c.description,
            )
            for c in contributions
        ]

    @staticmethod
    def _build_nutrients(nutrients: List[NutrientResult]) -> List[NutrientSchema]:
        return [
            NutrientSchema(name=n.name, value=n.value, unit=n.unit)
            for n in nutrients
        ]