from typing import Dict, Any
# 食品類別調整政策：針對特定類別的食品進行評分修正
# 設計原因：同樣的營養素含量，在不同食品類別中的健康意義不同
# 例如：堅果的飽和脂肪比油炸食品危害小；飲料的糖比水果的糖危害更大

class CategoryPolicy:

    MODIFIERS: Dict[str, Dict[str, Any]] = {

        "飲料類": {
            "sugar_penalty_multiplier": 1.8,   # 含糖飲料的糖分懲罰加重 1.8 倍
            "fiber_buffer_disabled":    True,  # 飲料沒有固態纖維，不允許纖維緩衝糖分懲罰
            "satiety_penalty":          5.0,   # 飲料飽足感低，易造成熱量過攝
            "source": "Ludwig et al. NEJM 2001（含糖飲料與肥胖）; WHO sugar guideline 2015"
        },

        "堅果及種子類": {
            "saturated_fat_multiplier": 0.5,   # 堅果飽和脂肪懲罰減半（以不飽和脂肪為主）
            "unsaturated_bonus":        8.0,   # 單元不飽和脂肪額外加分上限
            "nutrient_density_bonus":   1.15,  # 堅果整體營養密度較高，評分乘以 1.15
            "source": "Estruch et al. NEJM 2013 (PREDIMED); Hu et al. NEJM 1998"
        },


        "油脂類": {
            "saturated_fat_multiplier": 0.7,   # 植物油飽和脂肪懲罰略微減輕
            "unsaturated_bonus":        6.0,
            "base_offset":             -5.0,   # 基礎分數下調（油脂不適合單獨大量攝取）
            "source": "WHO fat and fatty acid expert consultation 2010"
        },


        "糕餅點心類": {
            "processing_penalty":        12.0,  # 高度加工懲罰
            "sugar_penalty_multiplier":   1.4,  # 糖分懲罰加重
            "sodium_penalty_multiplier":  1.2,  # 鈉懲罰加重（隱藏鈉的問題）
            "source": "Monteiro et al. Cell Metab 2019; Fiolet et al. BMJ 2018"
        },


        "加工調理食品及其他類": {
            "processing_penalty":        8.0,
            "sodium_penalty_multiplier": 1.3,
            "source": "Srour et al. BMJ 2019"
        },


        "蔬菜類": {
            "nutrient_density_bonus":   1.1,   # 蔬菜整體評分加成
            "base_offset":              3.0,   # 基礎分數上調（公衛角度鼓勵蔬菜攝取）
            "source": "GBD 2019 Diet Collaborators, Lancet 2019"
        },

        "魚貝類": {
            "omega3_bonus":             10.0,  # 海鮮 Omega-3 額外加分（EPA/DHA 心血管效益）
            "nutrient_density_bonus":    1.05,
            "source": "Mozaffarian & Rimm, JAMA 2006"
        },
    }

    @classmethod
    def get(cls, category: str) -> Dict[str, Any]:

        if not category:
            return {}
        for key, config in cls.MODIFIERS.items():
            if key in category:
                return config
        return {}