"""Deficit and stable componentwise reductions."""
import math
from fractions import Fraction
from tals.models.equilibrium import equilibrium


def deficit(instance, selected=(), *, opinions=None, arithmetic="exact"):
    x = equilibrium(instance, selected, arithmetic) if opinions is None else opinions

    if arithmetic == "float":
        return math.fsum(max(0.0, float(instance.thresholds[v]) - float(x[v])) for v in instance.candidates)

    return sum((max(0, instance.thresholds[v] - x[v]) for v in instance.candidates), Fraction(0))


def complementary_deficits(instance, followers, y, arithmetic):
    cast = Fraction if arithmetic == "exact" else float

    return [max(cast(0), val - cast(1 - instance.thresholds[v])) for v, val in zip(followers, y, strict=True)]


def sum_values(values, arithmetic):
    return sum(values, Fraction(0)) if arithmetic == "exact" else math.fsum(values)
