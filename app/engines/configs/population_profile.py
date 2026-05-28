from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, Optional

@dataclass(frozen=True)
class NutrientSpec:
    dv:     Optional[float] = None   
    mrv:    Optional[float] = None   
    weight: float           = 1.0   


@dataclass(frozen=True)
class PopulationStrategy:
    name:        str
    description: str
    source:      str
    overrides:   Dict[str, NutrientSpec] = field(default_factory=dict)

    def get_dv(self, nutrient: str, default_dv: float) -> Optional[float]:
        if nutrient not in self.overrides:
            return default_dv
        spec = self.overrides[nutrient]
        return spec.dv

    def get_mrv(self, nutrient: str, default_mrv: float) -> float:
        if nutrient not in self.overrides:
            return default_mrv
        spec = self.overrides[nutrient]
        return spec.mrv if spec.mrv is not None else default_mrv

    def get_weight_multiplier(self, nutrient: str) -> float:
        if nutrient not in self.overrides:
            return 1.0
        return self.overrides[nutrient].weight


# 族群營養需求設定：針對不同族群調整 DV / MRV 與評分權重
# 支援族群：一般成人、慢性腎臟病（CKD）、糖尿病、孕婦、健身增肌
# 資料來源：各族群的官方臨床指引
_GENERAL_ADULT = PopulationStrategy(
    name="一般成人",
    description="19–50 歲健康成人，IOM DRI 2006 / 台灣 DRI 第八版",
    source="IOM DRI 2006; 台灣衛生署國人膳食營養素參考攝取量第八版 2020",
    overrides={},   # 使用 NutritionReference 的預設值，不做調整
)

_CKD = PopulationStrategy(
    name="慢性腎臟病",
    description="慢性腎臟病（CKD 3–5 期），限制鉀、磷、鈉；蛋白質降低",
    source="KDOQI Guidelines 2020; Kalantar-Zadeh et al. NEJM 2017",
    overrides={
        "potassium":  NutrientSpec(dv=None),      # 鉀：從正向評分移除（需嚴格限制）
        "phosphorus": NutrientSpec(dv=None),      # 磷：從正向評分移除
        "sodium":     NutrientSpec(mrv=1000.0),   # 鈉上限收緊至 1000mg（比一般成人更嚴）
        "protein":    NutrientSpec(dv=35.0, weight=0.7),  # 蛋白質需求降低（減少含氮廢物）
    },    
)

_DIABETES = PopulationStrategy(
    name="糖尿病",
    # 糖尿病患者需嚴格控制血糖，強化糖分與飽和脂肪限制，提升纖維重要性
    # 資料來源：ADA Standards of Medical Care 2023; Evert et al. Diabetes Care 2019    
    description="第 2 型糖尿病，強化糖與飽和脂肪限制，提升纖維重要性",
    source="ADA Standards of Medical Care 2023; Evert et al. Diabetes Care 2019",
    overrides={
        "sugar":         NutrientSpec(mrv=25.0, weight=1.5),   # 糖上限砍半，權重提升
        "saturated_fat": NutrientSpec(mrv=14.0),               # 飽和脂肪上限降低
        "fiber":         NutrientSpec(dv=35.0, weight=1.5),    # 纖維需求與重要性提升    
    },
)

_PREGNANCY = PopulationStrategy(
    name="孕婦", 
    description="懷孕期（第 2–3 孕期），增加葉酸、鐵、蛋白質需求",
    source="IOM DRI for Pregnancy 2006; 台灣衛生署孕期營養建議 2020",
    overrides={
        "folate":  NutrientSpec(dv=600.0, weight=1.8),   # 葉酸：預防神經管缺陷，800–1000 mcg 建議
        "iron":    NutrientSpec(dv=27.0,  weight=1.5),   # 鐵：孕期需求從 10mg 增至 27mg
        "protein": NutrientSpec(dv=71.0,  weight=1.2),   # 蛋白質：胎兒組織發育
        "calcium": NutrientSpec(dv=1000.0, weight=1.3),  # 鈣：胎兒骨骼發育
    },
)

_ATHLETE = PopulationStrategy(
    name="健身增肌",
    description="積極增肌訓練者，蛋白質需求大幅提升",
    source="ISSN Position Stand 2017; Phillips & Van Loon, J Sports Sci 2011",
    overrides={
        "protein": NutrientSpec(dv=100.0, weight=2.0),   # 蛋白質 DV 提升至 100g（約 1.6g/kg × 62kg）
        "calcium": NutrientSpec(dv=1100.0, weight=1.1),  # 鈣：重訓族群骨密度需求
    },
)

_REGISTRY: Dict[str, PopulationStrategy] = {
    s.name: s for s in [
        _GENERAL_ADULT, _CKD, _DIABETES, _PREGNANCY, _ATHLETE,
    ]
}


class PopulationProfile:

    @classmethod
    def resolve(cls, population: str) -> PopulationStrategy:
        if not population:
            return _GENERAL_ADULT
        if population in _REGISTRY:
            return _REGISTRY[population]
        for name, strategy in _REGISTRY.items():
            if name in population or population in name:
                return strategy
        return _GENERAL_ADULT

    @classmethod
    def list_available(cls) -> list:
        return list(_REGISTRY.keys())