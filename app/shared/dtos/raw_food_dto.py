from typing import Dict, Any, List
from dataclasses import dataclass

@dataclass(frozen=True)
class RawFoodDTO:
    basic_info: Dict[str, Any]
    nutrients: List[Dict[str, Any]]