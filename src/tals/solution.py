"""Algorithm results; numerical and mathematical status are separate."""
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Any


@dataclass(frozen=True)
class Step:
    node: int | str
    gain: Fraction | float
    arithmetic: str
    deficit_before: Fraction | float


@dataclass
class Solution:
    selected: tuple
    algorithm: str
    arithmetic: str
    feasible: bool
    certificate: str
    opinions: dict = field(default_factory=dict)
    trace: list[Step] = field(default_factory=list)
    exact_choices: bool = False
    optimal: bool = False
    fallbacks: int = 0
    diagnostics: dict[str, Any] = field(default_factory=dict)

    @property
    def cardinality(self):
        return len(self.selected)
