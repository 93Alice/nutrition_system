from typing import Dict, NamedTuple


class PortionInfo(NamedTuple):
    typical_g:    float
    unit_label:   str
    is_condiment: bool = False


class PortionContext:
    PORTIONS: Dict[str, PortionInfo] = {
        "穀物類":             PortionInfo(typical_g=150.0, unit_label="一碗(150g)"),
        "澱粉類":             PortionInfo(typical_g=100.0, unit_label="一份(100g)"),

        "肉類":               PortionInfo(typical_g=80.0,  unit_label="一份(80g)"),
        "魚貝類":             PortionInfo(typical_g=80.0,  unit_label="一份(80g)"),
        "蛋類":               PortionInfo(typical_g=55.0,  unit_label="一顆(55g)"),
        "豆類":               PortionInfo(typical_g=80.0,  unit_label="一份(80g)"),

        "乳品類":             PortionInfo(typical_g=240.0, unit_label="一杯(240ml)"),

        "蔬菜類":             PortionInfo(typical_g=100.0, unit_label="一份(100g)"),
        "水果類":             PortionInfo(typical_g=150.0, unit_label="一份(150g)"),
        "菇類":               PortionInfo(typical_g=100.0, unit_label="一份(100g)"),
        "藻類":               PortionInfo(typical_g=30.0,  unit_label="一份(30g)"),

        "堅果及種子類":       PortionInfo(typical_g=30.0,  unit_label="一份(30g)"),
        "油脂類":             PortionInfo(typical_g=10.0,  unit_label="一茶匙(10g)", is_condiment=True),

        "飲料類":             PortionInfo(typical_g=240.0, unit_label="一杯(240ml)"),
        "糕餅點心類":         PortionInfo(typical_g=50.0,  unit_label="一份(50g)"),
        "糖類":               PortionInfo(typical_g=10.0,  unit_label="一茶匙(10g)", is_condiment=True),

        "調味料及香辛料類":   PortionInfo(typical_g=10.0,  unit_label="一份(10g)",  is_condiment=True),
        "加工調理食品及其他類": PortionInfo(typical_g=100.0, unit_label="一份(100g)"),
    }

    DEFAULT = PortionInfo(typical_g=100.0, unit_label="每100g")

    @classmethod
    def get(cls, category: str) -> PortionInfo:
        if not category:
            return cls.DEFAULT
        for key, info in cls.PORTIONS.items():
            if key in category:
                return info
        return cls.DEFAULT

    @classmethod
    def get_factor(cls, category: str) -> float:
        return cls.get(category).typical_g / 100.0

    @classmethod
    def build_context_note(cls, category: str, nutrition_score: float) -> str:
        info = cls.get(category)

        if info.typical_g == 100.0:
            return ""

        if info.is_condiment:
            return (
                f"【份量提示】此類食品典型攝取量為 {info.unit_label}，"
                f"以實際份量計算，對整日營養的影響遠小於 per-100g 數值所顯示的。"
            )

        factor = info.typical_g / 100.0
        adjusted = round(nutrition_score * factor, 1)
        return (
            f"【份量提示】典型一份 {info.unit_label}，"
            f"份量調整後評分約 {adjusted}（原分 {nutrition_score} × {factor:.1f}）。"
        )