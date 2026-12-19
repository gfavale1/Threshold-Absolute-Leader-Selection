"""Literal constructions from the theoretical notes from the professor"""
from fractions import Fraction
import networkx as nx
from tals.instance import TALSInstance


def path_example(nonuniform=False):
    return TALSInstance(nx.path_graph(5), frozenset({0, 4}),
                        {1: Fraction(3, 4) if nonuniform else Fraction(1, 2),
                         2: Fraction(1) if nonuniform else Fraction(1, 2),
                         3: Fraction(3, 4) if nonuniform else Fraction(1, 2)}, "path_example")


def scaling_example(p=20):
    if type(p) is not int or p < 1:
        raise ValueError("p must be a positive integer")

    return TALSInstance(nx.Graph([("a", "s0"), ("b", "s0")]), frozenset({"s0"}),
                        {"a": 1, "b": Fraction(1, 2**p)}, "scaling")


def triangle_example(p=20):
    if type(p) is not int or p < 2:
        raise ValueError("p must be >= 2")

    return TALSInstance(nx.complete_graph(["a", "b", "s0"]), frozenset({"s0"}),
                        {"a": 1, "b": Fraction(1, 2) + Fraction(1, 2**p)}, "triangle")


def exponential_deficit(m=5):
    if type(m) is not int or m < 5:
        raise ValueError("m must be >= 5")

    g = nx.path_graph(range(1, m + 1))
    g.add_edges_from(("a", i) for i in range(1, m + 1))
    g.add_edges_from([("a", "s0"), (m, "s0")])
    t = {i: int(i == 1) for i in range(1, m + 1)}
    t["a"] = 1

    return TALSInstance(g, frozenset({"s0"}), t, "exponential_deficit")


def greedy_lower_bound(k=2):
    if type(k) is not int or k < 2:
        raise ValueError("k must be >= 2")

    n_paths = k * (k + 1)
    zeros = {f"z{j}" for j in range(2 * n_paths)}
    g = nx.Graph()
    g.add_edges_from((v, z) for v in ("a", "b", "c") for z in sorted(zeros))
    t = {"a": 0, "b": 0, "c": 1}

    for i in range(1, k + 1):
        path = [f"p{i}_{j}" for j in range(1, 2 * i + 1)]
        nx.add_path(g, path)
        g.add_edges_from(("c", v) for v in path)
        g.add_edges_from([("a", path[0]), ("b", path[0])])
        t.update((v, int(v == path[-1])) for v in path)

    return TALSInstance(g, frozenset(zeros), t, "greedy_lower_bound")


def path_weights(k):
    """lambda_i = 1/W_(2i); an independent recurrence oracle."""
    if k < 1:
        raise ValueError("k must be positive")

    w = [7, 18]

    while len(w) < 2 * k - 1:
        w.append(3 * w[-1] - w[-2])

    return tuple(Fraction(1, w[2 * i]) for i in range(k))
