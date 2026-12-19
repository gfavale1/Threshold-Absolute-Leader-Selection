"""Threshold-capped coverage on the fixed candidate ground set."""
from fractions import Fraction
from tals.models.equilibrium import equilibrium


def coverage(instance, selected=(), *, opinions=None, arithmetic="exact"):
    x = equilibrium(instance, selected, arithmetic) if opinions is None else opinions

    if arithmetic == "float":
        import math
        return math.fsum(min(float(instance.thresholds[v]), float(x[v])) for v in instance.candidates)

    return sum((min(x[v], instance.thresholds[v]) for v in instance.candidates), Fraction(0))


def marginal(instance, selected, node, arithmetic="exact"):
    s = instance.leaders(selected)

    if node not in instance.thresholds:
        raise ValueError("Not a candidate")

    if node in s:
        return Fraction(0) if arithmetic == "exact" else 0.0

    return coverage(instance, s | {node}, arithmetic=arithmetic) - coverage(instance, s, arithmetic=arithmetic)
