"""Validated immutable topology and rational thresholds."""
from dataclasses import dataclass
from fractions import Fraction
from types import MappingProxyType
from typing import Mapping
import networkx as nx

Node = int | str


def node_key(node):
    return (0, node) if type(node) is int else (1, node)


def rational(value):
    # Reject binary floats: use strings, integers or Fraction explicitly.
    if isinstance(value, bool) or isinstance(value, float):
        raise TypeError("Thresholds must be exact (e.g. '0.5' or '1/2').")
    if not isinstance(value, (int, str, Fraction)):
        raise TypeError("Unsupported threshold type")
    return Fraction(value)


@dataclass(frozen=True)
class TALSInstance:
    graph: nx.Graph
    s0: frozenset[Node]
    thresholds: Mapping[Node, Fraction]
    name: str = "instance"

    def __post_init__(self):
        g = self.graph
        if g.is_directed() or g.is_multigraph() or nx.number_of_selfloops(g):
            raise ValueError("Expected a simple undirected graph")

        if not len(g) or not nx.is_connected(g):
            raise ValueError("Expected a nonempty connected graph")

        if any(type(v) not in (int, str) for v in g):
            raise TypeError("Node labels must be integers or strings")

        if any(d.get("weight", 1) != 1 for _, _, d in g.edges(data=True)):
            raise ValueError("Weighted edges are not supported")

        s0 = frozenset(self.s0)

        if not s0 or not s0 <= set(g):
            raise ValueError("S0 must be a nonempty subset of V")

        u = set(g) - s0

        if set(self.thresholds) != u:
            raise ValueError("Exactly one threshold per candidate is required")

        t = {v: rational(self.thresholds[v]) for v in sorted(u, key=node_key)}

        if any(not 0 <= a <= 1 for a in t.values()):
            raise ValueError("Threshold outside [0,1]")

        # Copy only topology; graph attributes are not part of the mathematical instance.
        copy = nx.Graph()
        copy.add_nodes_from(sorted(g, key=node_key))
        copy.add_edges_from(g.edges())
        object.__setattr__(self, "graph", nx.freeze(copy))
        object.__setattr__(self, "s0", s0)
        object.__setattr__(self, "thresholds", MappingProxyType(t))

    @property
    def candidates(self):
        return tuple(self.thresholds)

    @property
    def target(self):
        return sum(self.thresholds.values(), Fraction(0))

    @property
    def binary(self):
        return all(t in (0, 1) for t in self.thresholds.values())

    def leaders(self, selected):
        result = frozenset(selected)
        if not result <= self.thresholds.keys():
            raise ValueError("S1 must be a subset of U")
        return result

    def followers(self, selected=()):
        s = self.leaders(selected)
        return tuple(v for v in self.candidates if v not in s)
