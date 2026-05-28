from app.engines.configs.normalization_profile import NormalizationProfile, TAIWAN_FDA_FALLBACK

# 分數標準化（Percentile Mapping）
# 將 ExtendedNRFModel 的原始分數（可能為負數或超過 100 的任意值）
# 映射至 0–100 的標準化區間

def normalize_score(raw_score: float, profile: NormalizationProfile) -> float:
    # 標準化公式：
    #   normalized = (raw_score - P5) / (P95 - P5) × 100
    #   最終分數 = clip(normalized, 0, 100)
    #
    # 直覺解讀：
    #   原始分數 = P5  → 標準化分數 = 0 分（倒數 5% 的食品）
    #   原始分數 = P95 → 標準化分數 = 100 分（前 5% 的食品）
    #   原始分數 = P50 → 標準化分數 ≈ 50 分（中位數食品）    
    p5 = profile.p5
    p95 = profile.p95

    if p95 <= p5:
        return 50.0

    normalized = ((raw_score - p5) / (p95 - p5)) * 100.0
    return max(0.0, min(100.0, round(normalized, 1)))


def normalize_score_with_fallback(raw_score: float) -> float:
    return normalize_score(raw_score, TAIWAN_FDA_FALLBACK)
