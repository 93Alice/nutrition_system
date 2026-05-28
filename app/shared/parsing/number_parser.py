import re
from decimal import Decimal, InvalidOperation
from typing import Any, Optional, Tuple

# 數值解析器：解析 FDA 原始字串格式的營養素值
# FDA 原始值可能包含特殊格式：
#   "微量"  → 0（解析為 Decimal("0")）
#   "未檢出" → 0
#   "trace"  → 0
#   "-"      → 0（表示未測定）
#   "<0.1"  → operator="<", value=0.1（低於偵測極限）
#   "365"   → Decimal("365")（一般數值）
#   "1,234" → Decimal("1234")（千位分隔符號，移除後解析）
#   "N/A"   → None（無資料）

_ZERO_MARKERS: frozenset[str] = frozenset({
    "trace", "微量", "未檢出", "-", "v", "n.d.", "tr", "(0)",
})

_VALID_OPERATORS: frozenset[str] = frozenset({"<", ">", "≤", "≥"})



class NumberParser:

    @staticmethod
    def parse_with_operator(
        value: Any,
    ) -> Tuple[Optional[Decimal], Optional[str], str]:
        # 回傳三元組：(數值, 運算子, 原始字串)
        # 運算子目前只有 "<"（低於偵測極限），其餘為 None        
        raw_str = str(value).replace("\xa0", " ").strip()

        if not raw_str or raw_str.upper() == "N/A":
            return None, None, "N/A"

        lower = raw_str.lower()
        if any(marker in lower for marker in _ZERO_MARKERS):
            return Decimal("0"), None, raw_str

        operator: Optional[str] = None
        if raw_str[0] in _VALID_OPERATORS:
            operator = raw_str[0]

        clean = raw_str.replace(",", "")
        match = re.search(r"[-+]?\d*\.?\d+", clean)
        if match:
            try:
                num_val = Decimal(match.group())
                return num_val, operator, raw_str
            except InvalidOperation:
                pass

        return None, None, raw_str

    @staticmethod
    def parse_decimal(value: Any) -> Optional[Decimal]:
        val, _, _ = NumberParser.parse_with_operator(value)
        return val

    @staticmethod
    def parse_float(value: Any, default: float = 0.0) -> float:
        dec = NumberParser.parse_decimal(value)
        return float(dec) if dec is not None else default

    @staticmethod
    def parse_raw_value(value: Any) -> str:
        if value is None:
            return "0"
        return str(value).strip()