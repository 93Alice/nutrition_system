from typing import Dict

# 生物利用率校正係數（Bioavailability Correction Factors）
# 食品標示的礦物質含量≠人體實際吸收量；植物性食品因含植酸（phytate）、
# 草酸（oxalate）等抑制因子，礦物質吸收率明顯低於動物性食品

class BioavailabilityConfig:

    IRON: Dict[str, float] = {
        # 血基質鐵（heme iron）vs 非血基質鐵（non-heme iron）的吸收率差異
        # 血基質鐵（動物性）：吸收率約 15-35%；非血基質鐵（植物性）：約 2-20%
        # 係數 > 1.0 表示評分乘以該係數（高吸收率食物給予加成）        
        "肉類":           2.5,   
        "魚貝類":         2.0,   
        "蛋類":           1.2,   # 蛋含卵黃磷蛋白，略為抑制鐵吸收
        "乳品類":         0.8,   # 牛奶中的鈣會競爭鐵的吸收
        "蔬菜類":         0.7,   # 非血基質鐵，植酸/草酸抑制
        "豆類":           0.8,   # 非血基質鐵，但維生素C可提升 
        "穀物類":         0.8,   # 非血基質鐵，植酸抑制明顯
        "堅果及種子類":   0.8,   
        "藻類":           0.6,   
        "水果類":         0.9,   
    }
    # 鋅與鈣的生物利用率邏輯類似，動物性 > 植物性
    # 參考：Hallberg & Hulthen. Am J Clin Nutr 2000; Lönnerdal. J Nutr 2000

    ZINC: Dict[str, float] = {
        "肉類":           1.8,   
        "魚貝類":         2.0,  
        "蛋類":           1.3,
        "乳品類":         1.2,   
        "豆類":           0.7,   
        "穀物類":         0.7,   
        "堅果及種子類":   0.75,
        "蔬菜類":         0.8,
    }


    CALCIUM: Dict[str, float] = {
        "乳品類":         1.1,   
        "魚貝類":         1.0,
        "蛋類":           0.9,
        "豆類":           0.8,  
        "蔬菜類":         0.5,  
        "穀物類":         0.7, 
        "堅果及種子類":   0.7,
        "藻類":           0.6,
    }

    DEFAULT = 1.0

    @classmethod
    def get_iron_factor(cls, category: str) -> float:
        return cls._lookup(cls.IRON, category)

    @classmethod
    def get_zinc_factor(cls, category: str) -> float:
        return cls._lookup(cls.ZINC, category)

    @classmethod
    def get_calcium_factor(cls, category: str) -> float:
        return cls._lookup(cls.CALCIUM, category)

    @classmethod
    def _lookup(cls, table: Dict[str, float], category: str) -> float:
        if not category:
            return cls.DEFAULT
        for key, factor in table.items():
            if key in category:
                return factor
        return cls.DEFAULT