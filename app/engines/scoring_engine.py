from dataclasses import dataclass, field
from typing import Any, Dict, Optional
from app.engines.schemas.engine_dto import EngineFoodInput
from app.engines.schemas.engine_output_dto import ScoringOutput, EngineMetadata
from app.engines.scoring.interfaces import IScoringModel
from app.engines.scoring.normalizer import normalize_score, normalize_score_with_fallback
from app.engines.configs.normalization_profile import NormalizationProfile, TAIWAN_FDA_FALLBACK

# 評分引擎（Scoring Engine）：系統的評分核心，整合模型計算與標準化
# 職責：
#   1. 呼叫 IScoringModel（目前為 ExtendedNRFModel）計算原始分數
#   2. 使用 NormalizationProfile 將原始分數標準化至 0–100
#   3. 根據最終分數分類風險等級（risk_level）
#   4. 封裝所有中間結果（contributions, adjustments, metadata）

@dataclass(frozen=True)
class _ScoringResult:
    final_score: float
    risk_level: str
    metadata: Dict[str, Any] = field(default_factory=dict)


class ScoringEngine:

    def __init__(self, model: IScoringModel) -> None:
        self.model = model

    def execute(
        self,
        data: EngineFoodInput,
        category: str = "",
        population: str = "",
        profile: Optional[NormalizationProfile] = None,
    ) -> ScoringOutput:
        # 風險等級分類（基於最終標準化分數）：
        #   ≥ 80 → EXCELLENT (Nutrient Dense)
        #   ≥ 60 → GOOD
        #   ≥ 40 → FAIR (Energy Dense)
        #   < 40 → POOR (Highly Processed / High Risk)        
        breakdown = self.model.calculate_score(
            data, category=category, population=population,
        )

        if profile is not None:
            final_score = normalize_score(breakdown.raw_score, profile)
            used_profile = profile
        else:
            final_score = normalize_score_with_fallback(breakdown.raw_score)
            used_profile = TAIWAN_FDA_FALLBACK

        risk_level = self._classify_risk(final_score)

        engine_meta_raw: Dict[str, Any] = breakdown.metadata
        engine_metadata = EngineMetadata(
            nova_level=engine_meta_raw.get("nova_level"),
            gi_estimate=engine_meta_raw.get("gi_estimate"),
            gl_value=engine_meta_raw.get("gl_value"),
            protein_quality=engine_meta_raw.get("protein_quality"),
            norm_method="percentile_mapping",
            norm_p5=used_profile.p5,
            norm_p95=used_profile.p95,
            norm_source=used_profile.source_tag,
            category_applied=category,
            population=population or "一般成人",
            raw_nrf_score=round(breakdown.raw_score, 2),
        )

        return ScoringOutput(
            final_score=final_score,
            risk_level=risk_level,
            contributions=breakdown.contributions,
            adjustments=breakdown.adjustments,
            metadata=engine_metadata,
        )

    @staticmethod
    def _classify_risk(final_score: float) -> str:
        if final_score >= 80:
            return "EXCELLENT (Nutrient Dense)"
        elif final_score >= 60:
            return "GOOD"
        elif final_score >= 40:
            return "FAIR (Energy Dense)"
        else:
            return "POOR (Highly Processed / High Risk)"
