from typing import Dict, List, Optional

# 營養素名稱分類學（Nutrient Taxonomy）
# 核心功能：將 FDA 原始中文營養素名稱映射至系統內部標準鍵名
#
# 問題背景：FDA 使用中文名稱（如「粗蛋白」「視網醇當量(RE)」），
#           評分引擎使用英文鍵名（如 "protein"、"vitamin_a"）
# 優先順序規則：
#   - 部分營養素有多個來源（如維生素 A 有 IU 與 mcg RAE 兩種單位）
#   - STANDARD_PRIORITY 定義採用優先順序（優先使用更精確的 mcg RAE 值）

FDA_TO_STANDARD: Dict[str, str] = {
    # 熱量（優先使用「修正熱量」，此為扣除不可消化成分後的淨熱量）    
    "修正熱量":                 "calories", 
    "熱量":                     "calories",

    # 宏量營養素
    "粗蛋白":                   "protein",
    "粗脂肪":                   "total_fat",
    "總碳水化合物":             "total_carb",
    "膳食纖維":                 "fiber",
    "糖質總量":                 "sugar",

    "飽和脂肪":                 "saturated_fat",
    "反式脂肪":                 "trans_fat",
    "膽固醇":                   "cholesterol",

    "脂肪酸M總量":              "mufa",

    # 脂肪酸（使用 IUPAC 命名法）
    "次亞麻油酸(18:3)":   "omega3_ala",  # α-次亞麻油酸（植物性 Omega-3）
    "廿碳五烯酸(20:5)":   "omega3_epa",  # EPA（魚油 Omega-3）
    "廿二碳六烯酸(22:6)": "omega3_dha",  # DHA（魚油 Omega-3）
    "亞麻油酸(18:2)":     "omega6_la",   # 亞油酸（主要 Omega-6）
    "花生油酸(20:4)":     "omega6_ara",  # 花生四烯酸（促發炎 Omega-6）

    "鈉":                       "sodium",
    "鉀":                       "potassium",
    "鈣":                       "calcium",
    "鎂":                       "magnesium",
    "鐵":                       "iron",
    "鋅":                       "zinc",
    "磷":                       "phosphorus",

    # 維生素 A（優先使用 mcg RAE，其次 IU）    
    "視網醇當量(RE)":    "vitamin_a",   # 優先（更精確）
    "維生素A總量(IU)":   "vitamin_a",   # 備用（需換算：1 IU = 0.3 mcg RAE）  

    "維生素D總量(ug)":          "vitamin_d",    
    "維生素D總量(IU)":          "vitamin_d",   

    "維生素C":                  "vitamin_c",
    "維生素B1":                 "vitamin_b1",
    "維生素B2":                 "vitamin_b2",
    "菸鹼素":                   "niacin",
    "葉酸":                     "folate",

    "酥胺酸(Thr)":              "aa_thr",
    "纈胺酸(Val)":              "aa_val",
    "甲硫胺酸(Met)":            "aa_met",
    "異白胺酸(Ile)":            "aa_ile",
    "白胺酸(Leu)":              "aa_leu",
    "苯丙胺酸(Phe)":            "aa_phe",
    "離胺酸(Lys)":              "aa_lys",
    "色胺酸(Trp)":              "aa_trp",
    "組胺酸(His)":              "aa_his",
    "胱胺酸(Cys)":              "aa_cys",
    "酪胺酸(Tyr)":              "aa_tyr",
}

# 優先順序定義（當同一食品有多個來源時）
STANDARD_PRIORITY: Dict[str, List[str]] = {
    "calories":  ["修正熱量", "熱量"],                  # 修正熱量優先
    "vitamin_a": ["視網醇當量(RE)", "維生素A總量(IU)"],  # mcg RAE 優先
    "vitamin_d": ["維生素D總量(ug)", "維生素D總量(IU)"],
}

AMINO_ACID_KEYS: frozenset[str] = frozenset({
    "aa_thr", "aa_val", "aa_met", "aa_ile", "aa_leu",
    "aa_phe", "aa_lys", "aa_trp", "aa_his", "aa_cys", "aa_tyr",
})

ESSENTIAL_AMINO_ACID_KEYS: frozenset[str] = frozenset({
    "aa_thr", "aa_val", "aa_met", "aa_ile", "aa_leu",
    "aa_phe", "aa_lys", "aa_trp",
})



class NutrientTaxonomy:

    @staticmethod
    def resolve_name(raw_name: str) -> str:
        return FDA_TO_STANDARD.get(raw_name, raw_name)

    @staticmethod
    def get_priority_index(raw_name: str, std_key: str) -> int:
        order = STANDARD_PRIORITY.get(std_key, [])
        try:
            return order.index(raw_name)
        except ValueError:
            return 9999

    @staticmethod
    def has_priority_rule(std_key: str) -> bool:
        return std_key in STANDARD_PRIORITY

    @staticmethod
    def is_amino_acid(std_key: str) -> bool:
        return std_key in AMINO_ACID_KEYS

    @staticmethod
    def is_essential_amino_acid(std_key: str) -> bool:
        return std_key in ESSENTIAL_AMINO_ACID_KEYS