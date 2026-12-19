"""Leaf construction of Theorem 4 (connected inputs)."""
from fractions import Fraction
import networkx as nx
from tals.instance import TALSInstance


def leaf_reduction(h, counts, thresholds, name):
    if h.is_directed() or h.is_multigraph() or nx.number_of_selfloops(h):
        raise ValueError("Source must be a simple undirected graph")

    if len(h) < 2 or not nx.is_connected(h):
        raise ValueError("Reduction requires a connected graph with at least two vertices")

    g = nx.Graph(h)
    used = set(g)
    zero = set()
    serial = 0

    for v in h:
        for _ in range(counts[v]):
            while f"__zero_{serial}" in used:
                serial += 1
            z = f"__zero_{serial}"
            serial += 1
            used.add(z)
            zero.add(z)
            g.add_edge(v, z)

    return TALSInstance(g, frozenset(zero), thresholds, name)


def vertex_cover_instance(h):
    return leaf_reduction(h, dict(h.degree()), {v: Fraction(1, 2) for v in h}, "vertex_cover")


def is_vertex_cover(h, selected):
    s = set(selected)
    return s <= set(h) and all(u in s or v in s for u, v in h.edges)
