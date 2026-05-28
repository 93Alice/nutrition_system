from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Optional

# 評分標準化設定檔（Normalization Profile）
# 目的：將評分引擎計算出的「原始分數（raw score）」對應到 0–100 的最終分數
# 方法：百分位數映射（Percentile Mapping）
#   - P5（第 5 百分位）映射到 0 分
#   - P95（第 95 百分位）映射到 100 分
# 優點：使評分具有「相對意義」——分數反映的是食品在整個 FDA 資料庫中的相對表現

@dataclass
class NormalizationProfile:
    p5:   float   # 第 5 百分位原始分數（低於此分數的食品約佔 5%，映射到 0 分）
    p50:  float   # 中位數（資料庫中間水準）
    p95:  float   # 第 95 百分位原始分數（高於此分數的食品約佔 5%，映射到 100 分）
    mean: float   # 平均值
    stdev: float  # 標準差
    skew: float   # 偏度（正值表示右偏，資料集中在低分區）
    n:    int     # 計算用的樣本數（= 資料庫中有效食品筆數）
    source_tag:  str             = "unknown"
    version:     str             = "0.0.0"       
    computed_at: Optional[datetime] = None         


    @property
    def range_width(self) -> float:
        return self.p95 - self.p5

    @property
    def is_right_skewed(self) -> bool:
        return self.skew > 0.1

    @property
    def is_fallback(self) -> bool:
        return self.computed_at is None



    def is_stale(self, days: int = 30) -> bool:
        if self.computed_at is None:
            return False

        expiry = self.computed_at + timedelta(days=days)
        return datetime.now(tz=timezone.utc) > expiry

    def summary(self) -> str:
        fallback_tag = " [FALLBACK]" if self.is_fallback else ""
        stale_tag    = " [STALE]"    if self.is_stale()  else ""
        computed_str = (
            self.computed_at.strftime("%Y-%m-%d %H:%M UTC")
            if self.computed_at else "N/A"
        )
        return (
            f"[{self.source_tag} v{self.version}]{fallback_tag}{stale_tag} "
            f"n={self.n}, "
            f"p5={self.p5:.1f}, p50={self.p50:.1f}, p95={self.p95:.1f}, "
            f"mean={self.mean:.1f}, stdev={self.stdev:.1f}, skew={self.skew:.3f}, "
            f"computed={computed_str}"
        )

# 靜態 Fallback Profile：當資料庫筆數不足時使用的預設值
# 此值根據實際 FDA 資料集（~2213 筆食品）分析得出
TAIWAN_FDA_FALLBACK = NormalizationProfile(
    p5=316.0,
    p50=710.0,
    p95=950.0,
    mean=563.0,
    stdev=804.0,
    skew=-0.183,
    n=100,
    source_tag="taiwan_fda_fallback",
    version="2025.05.1",  
    computed_at=None,  # None 表示靜態 fallback，非動態計算
)