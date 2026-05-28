from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass(frozen=True)
class EngineMetadata:

    nova_level: Optional[int] = None

    gi_estimate: Optional[float] = None

    gl_value: Optional[float] = None

    protein_quality: Optional[float] = None

    norm_method: str = "percentile_mapping"

    norm_p5: float = 0.0

    norm_p95: float = 0.0

    norm_source: str = "unknown"

    category_applied: str = ""

    population: str = "一般成人"

    raw_nrf_score: float = 0.0


@dataclass(frozen=True)
class ScoringOutput:

    final_score: float

    risk_level: str

    contributions: Dict[str, float] = field(default_factory=dict)

    adjustments: Dict[str, Any] = field(default_factory=dict)

    metadata: EngineMetadata = field(default_factory=EngineMetadata)
