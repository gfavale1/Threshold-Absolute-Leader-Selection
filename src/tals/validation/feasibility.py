"""Independent feasibility certification: reachability or exact equations.

A small residual alone is never a certificate. An optional rigorous rational
residual enclosure uses ||L_FF^{-1}||_infinity <= |F|².
"""
from collections import deque
from dataclasses import dataclass
from fractions import Fraction
import math
from sympy import Matrix


@dataclass(frozen=True)
class Certificate:
    feasible: bool
    method: str
    violations: tuple = ()
    error_bound: Fraction | None = None


def reachable_from_zero(instance, selected):
    blocked = instance.leaders(selected)
    seen = set(instance.s0)
    queue = deque(seen)

    while queue:
        for w in instance.graph[queue.popleft()]:
            if w not in seen and w not in blocked:
                seen.add(w)
                queue.append(w)
    return seen


def independent_equilibrium(instance, selected):
    """Independent assembly from neighbor equations, SymPy exact inverse."""
    s = instance.leaders(selected)
    f = instance.followers(s)
    x = {v: Fraction(int(v in s)) for v in instance.graph}

    if not f:
        return x

    a = Matrix([[instance.graph.degree(v) if v == w else -int(instance.graph.has_edge(v, w))
                 for w in f] for v in f])
    b = Matrix([sum(w in s for w in instance.graph[v]) for v in f])

    if any(b):
        vals = a.inv(method="DM") * b
        x.update((v, Fraction(int(q.p), int(q.q))) for v, q in zip(f, vals, strict=True))

    return x


def verify(instance, selected, approximate=None):
    """Never accept feasibility on the basis of an ordinary float tolerance."""
    s = instance.leaders(selected)
    f = instance.followers(s)
    reachable = reachable_from_zero(instance, s)
    bad = tuple(v for v in f if instance.thresholds[v] == 1 and v in reachable)

    if bad:
        return Certificate(False, "reachability", bad)

    fractional = tuple(v for v in f if 0 < instance.thresholds[v] < 1 and v in reachable)

    if not fractional:
        return Certificate(True, "reachability")

    if approximate is not None:
        # Treat floating-point inputs as their exact dyadic values; reset boundaries.
        try:
            x = {v: Fraction(float(approximate[v])) for v in f}
            if not all(math.isfinite(float(z)) for z in x.values()):
                raise ValueError("Nonfinite opinions")

            x.update((v, Fraction(0)) for v in instance.s0)
            x.update((v, Fraction(1)) for v in s)
            res = max((abs(instance.graph.degree(v) * x[v] - sum(x[w] for w in instance.graph[v]))
                       for v in f), default=Fraction(0))
            bound = len(f)**2 * res
            bad = tuple(v for v in fractional if x[v] + bound < instance.thresholds[v])

            if bad:
                return Certificate(False, "rational_residual_enclosure", bad, bound)

            if all(x[v] - bound >= instance.thresholds[v] for v in fractional):
                return Certificate(True, "rational_residual_enclosure", (), bound)

        except (ValueError, OverflowError, KeyError, TypeError):
            pass

    x = independent_equilibrium(instance, s)
    bad = tuple(v for v in fractional if x[v] < instance.thresholds[v])

    return Certificate(not bad, "independent_rational_solve", bad)
