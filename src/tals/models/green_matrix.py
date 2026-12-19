"""Proposition 5: exact and numerical rank-one grounded inverse updates."""
from dataclasses import dataclass
from fractions import Fraction
import numpy as np
from scipy.linalg import solve
from .laplacian import grounded
from tals.validation.exact_arithmetic import exact_inverse


@dataclass
class GreenState:
    followers: tuple
    gamma: np.ndarray
    y: np.ndarray  # complementary opinions: 1 - x
    arithmetic: str

    @classmethod
    def initialize(cls, instance, arithmetic="exact"):
        if arithmetic not in {"exact", "float"}:
            raise ValueError("Unknown arithmetic")
        f = instance.candidates
        a = grounded(instance, f)
        if arithmetic == "exact":
            gamma = exact_inverse(a)
            y = np.array([Fraction(1)] * len(f), dtype=object)
        else:
            gamma = solve(a.astype(float), np.eye(len(f)), assume_a="pos") if f else np.empty((0, 0))
            y = np.ones(len(f))
        return cls(f, gamma, y, arithmetic)

    def increments(self, i):
        """Increase in x for all current followers, including selected i."""
        pivot = self.gamma[i, i]
        if pivot <= 0 or (self.arithmetic == "float" and not np.isfinite(pivot)):
            raise ArithmeticError("Invalid Green diagonal")
        return self.gamma[:, i] * (self.y[i] / pivot)

    def promote(self, i):
        keep = np.arange(len(self.followers)) != i
        delta = self.increments(i)
        col = self.gamma[keep, i].copy()
        row = self.gamma[i, keep].copy()
        pivot = self.gamma[i, i]
        self.gamma = self.gamma[np.ix_(keep, keep)] - np.outer(col, row) / pivot
        self.y = (self.y - delta)[keep]
        self.followers = tuple(v for j, v in enumerate(self.followers) if j != i)
        if self.arithmetic == "float" and (not np.all(np.isfinite(self.gamma)) or not np.all(np.isfinite(self.y))):
            raise ArithmeticError("Nonfinite rank-one update")

    def opinions(self, instance, selected):
        cast = Fraction if self.arithmetic == "exact" else float
        x = {v: cast(int(v in selected)) for v in instance.graph}
        x.update((v, cast(1) - y) for v, y in zip(self.followers, self.y, strict=True))
        return x
