from dataclasses import dataclass, field

# 評分引擎輸入資料傳輸物件（Input DTO）
# 設計為 frozen dataclass：不可變，確保評分過程的資料一致性
#
# 欄位說明：
@dataclass(frozen=True)
class EngineFoodInput:
    id: str           # FDA 整合編號（f{N}_{ID}），用於識別與日誌

    calories: float   # 修正熱量（kcal/100g）—— 評分的標準化基準

    # ── 宏量營養素 ──────────────────────────────────────────────────
    protein:  float   # 粗蛋白（g/100g）
    fiber:    float   # 膳食纖維（g/100g）

    # ── 微量營養素（正向指標）────────────────────────────────────────
    vitamin_a:   float  # 維生素 A（mcg RAE/100g）
    vitamin_c:   float  # 維生素 C（mg/100g）
    calcium:     float  # 鈣（mg/100g）
    iron:        float  # 鐵（mg/100g）
    potassium:   float  # 鉀（mg/100g）
    magnesium:   float  # 鎂（mg/100g）
    vitamin_b1:  float  # 維生素 B1 / 硫胺素（mg/100g）
    vitamin_b2:  float  # 維生素 B2 / 核黃素（mg/100g）
    niacin:      float  # 菸鹼素（mg NE/100g）
    folate:      float  # 葉酸（mcg DFE/100g）
    vitamin_d:   float  # 維生素 D（mcg/100g）
    zinc:        float  # 鋅（mg/100g）
    phosphorus:  float  # 磷（mg/100g）

    # ── 限制性指標（負向指標）────────────────────────────────────────
    saturated_fat: float  # 飽和脂肪（g/100g）
    sugar:         float  # 糖質總量（g/100g）
    sodium:        float  # 鈉（mg/100g）
    cholesterol:   float  # 膽固醇（mg/100g）
    trans_fat:     float  # 反式脂肪（g/100g）

    # ── 脂肪酸（選用，有則加分）─────────────────────────────────────
    omega3_ala:  float = 0.0  # 次亞麻油酸 18:3 n-3（植物性 Omega-3）
    omega3_epa:  float = 0.0  # 廿碳五烯酸 20:5 n-3（海洋性，EPA）
    omega3_dha:  float = 0.0  # 廿二碳六烯酸 22:6 n-3（海洋性，DHA）
    omega6_la:   float = 0.0  # 亞麻油酸 18:2 n-6（主要 Omega-6）
    omega6_ara:  float = 0.0  # 花生油酸 20:4 n-6（促發炎 Omega-6）
    mufa:        float = 0.0  # 單元不飽和脂肪酸總量（g/100g）
    total_fat:   float = 0.0  # 粗脂肪總量（用於計算 MUFA 比例）

    total_carb:  float = 0.0  # 總碳水化合物（用於計算可利用碳水 = total_carb - fiber）

    # ── 必需胺基酸（選用，用於計算蛋白質品質評分）──────────────────
    # FDA 資料庫約 30% 的食品有完整胺基酸數據
    aa_thr: float = 0.0   # 酥胺酸（Threonine）
    aa_val: float = 0.0   # 纈胺酸（Valine）
    aa_met: float = 0.0   # 甲硫胺酸（Methionine）
    aa_ile: float = 0.0   # 異白胺酸（Isoleucine）
    aa_leu: float = 0.0   # 白胺酸（Leucine）—— 最關鍵，觸發肌肉蛋白質合成（MPS）
    aa_phe: float = 0.0   # 苯丙胺酸（Phenylalanine）
    aa_lys: float = 0.0   # 離胺酸（Lysine）—— 穀物蛋白的限制胺基酸
    aa_trp: float = 0.0   # 色胺酸（Tryptophan）

    moisture: float = 0.0   ## 水分（g/100g）—— 用於飽足感指數計算

    # ── 便利計算屬性 ───────────────────────────────────────────────
    @property
    def omega3_marine(self) -> float:
        return self.omega3_epa + self.omega3_dha # EPA + DHA 合計（海洋性 Omega-3）

    @property
    def omega3_total(self) -> float:
        return self.omega3_ala + self.omega3_epa + self.omega3_dha

    @property
    def omega6_total(self) -> float:
        return self.omega6_la + self.omega6_ara

    @property
    def pufa_total(self) -> float:
        return self.omega3_total + self.omega6_total

    @property
    def omega6_omega3_ratio(self) -> float:
        # Omega-6 : Omega-3 比例，理想值 < 4:1
        # 現代西方飲食通常為 10:1 甚至 20:1，是慢性發炎的重要原因
        # 參考：Simopoulos AP. Biomed Pharmacother 2002        
        if self.omega3_total <= 0:
            return 0.0
        return self.omega6_total / self.omega3_total

    @property
    def pufa_sfa_ratio(self) -> float:
        if self.saturated_fat <= 0:
            return 0.0
        return self.pufa_total / self.saturated_fat

    @property
    def has_amino_acid_data(self) -> bool:
        # 判斷是否有胺基酸數據（任一胺基酸 > 0 即視為有數據）
        return any([
            self.aa_thr, self.aa_val, self.aa_met, self.aa_ile,
            self.aa_leu, self.aa_phe, self.aa_lys, self.aa_trp,
        ])

    @property
    def essential_amino_acids(self) -> dict:
        return {
            "thr": self.aa_thr,
            "val": self.aa_val,
            "met": self.aa_met,
            "ile": self.aa_ile,
            "leu": self.aa_leu,
            "phe": self.aa_phe,
            "lys": self.aa_lys,
            "trp": self.aa_trp,
        }