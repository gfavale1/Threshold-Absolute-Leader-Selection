"""Exact DS reduction, no implicit relabelling."""
from fractions import Fraction
from .vertex_cover import leaf_reduction


def dominating_set_instance(h):
    if len(h) < 2:
        raise ValueError("Expected at least two original vertices")

    delta = max(dict(h.degree()).values())
    m = 2 * delta**2 + 1

    return leaf_reduction(h, {v: m for v in h},
                          {v: Fraction(1, 2 * (m + h.degree(v))) for v in h}, "dominating_set")


def is_dominating_set(h, selected):
    s = set(selected)
    return s <= set(h) and all(v in s or any(w in s for w in h[v]) for v in h)
