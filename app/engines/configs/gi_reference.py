from typing import Optional

# 升糖指數（Glycemic Index, GI）參考值
# GI 是衡量食物升高血糖速度的指標（以純葡萄糖 GI=100 為基準）
# 本系統使用「類別 GI」估算值，而非個別食品實測值（FDA 資料未提供實測 GI）

_CATEGORY_GI: dict = {

    "穀物類":             65.0, # 精製穀物 GI 中高（白米飯約 64-72）
    "澱粉類":             85.0, # 精製澱粉（太白粉等）GI 高
    "肉類":               10.0, # 肉類幾乎不含碳水，GI 極低
    "魚貝類":             10.0,
    "蛋類":               10.0,
    "豆類":               28.0,   
    "乳品類":             36.0, # 乳品 GI 低中（乳糖消化較慢）

  
    "蔬菜類":             25.0,  # 非澱粉蔬菜 GI 低
    "水果類":             50.0,  # 水果 GI 中等（果糖代謝較慢，但仍需注意份量）
    "菇類":               15.0,   
    "藻類":               15.0,   


    "堅果及種子類":       15.0,   
    "油脂類":              5.0,  

    "糕餅點心類":         70.0,  # 高糖高精製澱粉，GI 高
    "飲料類":             60.0,   
    "糖類":               90.0, # 精製糖 GI 極高
    "調味料及香辛料類":   20.0,   
    "加工調理食品及其他類": 55.0, 
}

# 升糖負荷（Glycemic Load, GL）= GI × 可利用碳水化合物含量（g）÷ 100
# GL 比 GI 更能反映實際飲食中的血糖衝擊
# 分類標準（Jenkins et al. Am J Clin Nutr 2002）：
#   GL < 10 → 低升糖負荷
#   GL 10-20 → 中升糖負荷
#   GL > 20 → 高升糖負荷

_DEFAULT_GI = 55.0   



class GIReference:


    @classmethod
    def get_gi(
        cls,
        category: str,
        fiber_g: float = 0.0,
        processing_level: int = 1,
    ) -> float:

        base_gi = cls._get_base_gi(category)

        fiber_correction = min(fiber_g / 5.0, 3.0) * 10.0
        base_gi = max(base_gi - fiber_correction, 10.0)

        processing_correction = {1: 0.0, 2: 0.0, 3: 5.0, 4: 10.0}.get(processing_level, 0.0)
        base_gi = min(base_gi + processing_correction, 100.0)

        return base_gi

    @classmethod
    def _get_base_gi(cls, category: str) -> float:
        if not category:
            return _DEFAULT_GI

        for key, gi in _CATEGORY_GI.items():
            if key in category:
                return gi

        return _DEFAULT_GI

    @classmethod
    def classify_gl(cls, gl_value: float) -> str:
        if gl_value < 10:
            return "low"
        elif gl_value < 20:
            return "medium"
        else:
            return "high"