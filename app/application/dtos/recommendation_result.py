from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass(frozen=True)
class NutrientResult:
    name:  str
    value: str
    unit:  Optional[str]


@dataclass(frozen=True)
class ContributionResult:
    key:         str
    name_zh:     str
    score:       float
    direction:   str   # "positive" | "negative"
    description: str   # 給前端 tooltip 用


@dataclass(frozen=True)
class WarningResult:
    level:   str   # "warning" | "danger" | "safe_flag"
    message: str


@dataclass(frozen=True)
class RecommendationResult:

    integration_code: str
    sample_name_zh:   str
    category_name:    Optional[str]

    nutrition_score: float           # 最終營養評分 0 – 100
    grade:           str             # 營養等級（A / B / C / D / E）
    risk_level:      str             # EXCELLENT / GOOD / FAIR / POOR / UNSAFE

    nova_level:      Optional[int]   # 1 – 4
    gi_estimate:     Optional[float]
    gl_value:        Optional[float]
    protein_quality: Optional[float] # 0 – 100

    warnings:        List[WarningResult]

    analysis_notes:  List[str] 
    explanations:    List[str] 
    contributions:   List[ContributionResult]
    core_nutrients:  List[NutrientResult]