from dataclasses import dataclass, field
from typing import List


@dataclass(frozen=True)
class UserContext:
    user_id:      str
    allergens:    List[str] = field(default_factory=list)
    health_goals: List[str] = field(default_factory=list)
    weight_kg:    float     = 70.0
    population:   str       = ""