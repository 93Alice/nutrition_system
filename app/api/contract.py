from __future__ import annotations

# API 合約（Contract）：前後端共享的常數定義
# 版本：CONTRACT_VERSION = "4"
#
# 設計理念：
#   「單一事實來源（Single Source of Truth）」
#   所有的狀態碼、等級標籤、燈號值等字串常數，
#   統一在後端定義並透過 /api/contract 端點回傳給前端。
#   前端在應用程式啟動時載入這些常數（見 src/api/contractLoader.js）。
#
# 好處：
#   - 避免前後端各自寫死字串導致的不一致
#   - 若後端變更某個常數，前端立刻透過 ContractVersionError 得知版本不相容
#
# 合約版本控制：
#   - CONTRACT_VERSION 遞增時，前端的 EXPECTED_CONTRACT_VERSION 需同步更新
#   - 不相容時前端顯示「API Contract 版本不相容」錯誤，防止靜默失效

CONTRACT_VERSION = "4"



class ScoreGrade:
    EXCELLENT = "EXCELLENT"   # ≥ 80分
    GOOD      = "GOOD"        # ≥ 60分
    FAIR      = "FAIR"        # ≥ 40分
    POOR      = "POOR"        # < 40分
    UNSAFE    = "UNSAFE"      # 過敏原或明確危害

class RiskLevel:
    EXCELLENT = "EXCELLENT"   # 高營養密度
    GOOD      = "GOOD"        # 均衡
    FAIR      = "FAIR"        # 能量密度偏高
    POOR      = "POOR"        # 高度加工或高風險
    UNSAFE    = "UNSAFE"      # 明確危害（過敏原）


# ---------------------------------------------------------------------------
# 評分貢獻方向
# ---------------------------------------------------------------------------

class ContributionDirection:
    POSITIVE = "POSITIVE"
    NEGATIVE = "NEGATIVE"


# ---------------------------------------------------------------------------
# 警示等級
# ---------------------------------------------------------------------------

class WarningLevel:
    CRITICAL = "CRITICAL"    # 必須阻止食用（過敏原）
    HIGH     = "HIGH"        # 強烈建議避免（反式脂肪、極高鈉）
    MEDIUM   = "MEDIUM"      # 需注意份量（NOVA4、高 GL）


# ---------------------------------------------------------------------------
# 警示碼
# ---------------------------------------------------------------------------

class WarningCode:
    ALLERGEN_DETECTED  = "ALLERGEN_DETECTED"   # 過敏原警示
    TRANS_FAT_DETECTED = "TRANS_FAT_DETECTED"  # 反式脂肪警示
    ULTRA_PROCESSED    = "ULTRA_PROCESSED"     # NOVA 4 超加工警示
    HIGH_GLYCEMIC_LOAD = "HIGH_GLYCEMIC_LOAD"  # 高升糖負荷警示
    EXTREME_SODIUM     = "EXTREME_SODIUM"      # 極高鈉警示（≥ 60% MRV）
    GENERAL_WARNING    = "GENERAL_WARNING"     # 其他一般警示

# ---------------------------------------------------------------------------
# NOVA 加工程度
# ---------------------------------------------------------------------------

class ProcessingLevel:
    UNPROCESSED          = "UNPROCESSED"          # NOVA 1：未加工
    CULINARY_INGREDIENT  = "CULINARY_INGREDIENT"   # NOVA 2：廚房食材
    PROCESSED            = "PROCESSED"            # NOVA 3：加工食品
    ULTRA_PROCESSED      = "ULTRA_PROCESSED"      # NOVA 4：超加工食品


# ---------------------------------------------------------------------------
# 升糖負荷分類
# ---------------------------------------------------------------------------

class GlycemicLoadCategory:
    LOW    = "LOW"     # GL < 10
    MEDIUM = "MEDIUM"  # GL 10–20
    HIGH   = "HIGH"    # GL > 20


# ---------------------------------------------------------------------------
# 蛋白質品質分層
# ---------------------------------------------------------------------------

class ProteinQualityTier:
    HIGH   = "HIGH"    # ≥ 90
    MEDIUM = "MEDIUM"  # ≥ 60
    LOW    = "LOW"     # < 60


# ── 營養概覽 視覺化燈號 ──────────────────────────────────────────────────────
 
class TrafficLight:
    """
    交通燈語意值。
    前端依此決定顏色（綠 / 黃 / 紅）與圖示，無需自行計算。
    """
    GREEN  = "GREEN"   # 低含量（健康）（對限制指標：低；對益處指標：充足）
    AMBER  = "AMBER"   # 中含量（適量）
    RED    = "RED"     # 高含量（需限制）
 
 
class NutriLensMetric:
    CALORIES      = "calories"
    PROTEIN       = "protein"
    FIBER         = "fiber"
    SODIUM        = "sodium"
    SUGAR         = "sugar"
    SATURATED_FAT = "saturated_fat"    



def build_contract_payload() -> dict:
    return {
        "contract_version": CONTRACT_VERSION,
        "ScoreGrade": {
            k: v for k, v in vars(ScoreGrade).items()
            if not k.startswith("_")
        },
        "RiskLevel": {
            k: v for k, v in vars(RiskLevel).items()
            if not k.startswith("_")
        },
        "ContributionDirection": {
            k: v for k, v in vars(ContributionDirection).items()
            if not k.startswith("_")
        },
        "WarningLevel": {
            k: v for k, v in vars(WarningLevel).items()
            if not k.startswith("_")
        },
        "WarningCode": {
            k: v for k, v in vars(WarningCode).items()
            if not k.startswith("_")
        },
        "ProcessingLevel": {
            k: v for k, v in vars(ProcessingLevel).items()
            if not k.startswith("_")
        },
        "GlycemicLoadCategory": {
            k: v for k, v in vars(GlycemicLoadCategory).items()
            if not k.startswith("_")
        },
        "ProteinQualityTier": {
            k: v for k, v in vars(ProteinQualityTier).items()
            if not k.startswith("_")
        },
        "TrafficLight": {
            k: v for k, v in vars(TrafficLight).items()
            if not k.startswith("_")
        },
        "NutriLensMetric": {
            k: v for k, v in vars(NutriLensMetric).items()
            if not k.startswith("_")
        },
    }