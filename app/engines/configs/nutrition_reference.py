# 每日建議攝取量（DV）與最大建議量（MRV）參考值
# 資料來源：
#   - IOM Dietary Reference Intakes (2006)
#   - 台灣衛生署國人膳食營養素參考攝取量第八版 (2020)
#   - WHO 相關準則

class NutritionReference:
    DV: dict = {
        "protein":    50.0,    # g/day — IOM: 0.8g/kg × 62kg ≈ 50g（以標準體重估算）
        "fiber":      25.0,    # g/day — IOM AI：女性 25g，男性 38g，取保守值
        "vitamin_a":  700.0,   # mcg RAE/day — 台灣 DRI：女性 700 mcg
        "vitamin_c":  100.0,   # mg/day — 台灣 DRI：100mg
        "calcium":   1000.0,   # mg/day — IOM RDA：19–50 歲 1000mg
        "iron":        10.0,   # mg/day — 台灣 DRI：男性 10mg
        "potassium": 3500.0,   # mg/day — WHO/IOM AI：3500mg
        "magnesium":  350.0,   # mg/day — IOM RDA：男 420mg / 女 320mg，取中間值
        "vitamin_b1":   1.2,   # mg/day — IOM RDA
        "vitamin_b2":   1.3,   # mg/day — IOM RDA
        "niacin":      16.0,   # mg NE/day — IOM RDA
        "folate":     400.0,   # mcg DFE/day — IOM RDA
        "vitamin_d":   15.0,   # mcg/day — IOM RDA：600 IU = 15 mcg
        "zinc":         8.0,   # mg/day — IOM RDA：保守值（男 11mg / 女 8mg）
        "phosphorus": 700.0,   # mg/day — IOM RDA
    }    

    MRV: dict = {
        "saturated_fat": 20.0,   # g   — AHA: <10% × 2000kcal / 9kcal/g ≈ 22g，取 20g
        "sodium":      2000.0,   # mg  — WHO 2023: <2g/day
        "sugar":         50.0,   # g   — WHO 2015: <10% energy = 50g
        "cholesterol":  300.0,   # mg  — 傳統 DGA 上限
        "trans_fat":      2.0,   # g   — WHO: 1% energy ≈ 2g 為上限
    }

    MRV: dict = {
        # 最大建議量（Maximum Reference Value）：超過此量視為有健康風險
        "saturated_fat": 20.0,   # g/day — AHA：< 10% 總熱量 × 2000kcal ÷ 9kcal/g ≈ 22g，取 20g
        "sodium":      2000.0,   # mg/day — WHO 2023：< 2g/day
        "sugar":         50.0,   # g/day — WHO 2015 Free Sugar Guideline：< 10% 總熱量 ≈ 50g
        "cholesterol":  300.0,   # mg/day — 傳統 DGA 上限（現行指南已不設固定上限，保守沿用）
        "trans_fat":      2.0,   # g/day — WHO：< 1% 總熱量 ≈ 2g
    }    