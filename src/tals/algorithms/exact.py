"""Exact minimum-cardinality solvers: exhaustive search or binary min-cut."""
from itertools import combinations
import networkx as nx
from tals.validation.feasibility import verify, independent_equilibrium
from tals.solution import Solution


def binary_min_cut(instance):
    if not instance.binary:
        raise ValueError("Binary thresholds required")
    # Split each vertex into in/out nodes. Allow deleting terminals, forbid S0.
    flow = nx.DiGraph()
    source, sink = ("source",), ("sink",)
    flow.add_nodes_from([source, sink])
    infinity = len(instance.candidates) + 1

    for v in instance.graph:
        flow.add_edge((v, "in"), (v, "out"), capacity=infinity if v in instance.s0 else 1)
        if v in instance.s0:
            flow.add_edge(source, (v, "in"), capacity=infinity)
        elif instance.thresholds[v] == 1:
            flow.add_edge((v, "out"), sink, capacity=infinity)

    for u, v in instance.graph.edges:
        flow.add_edge((u, "out"), (v, "in"), capacity=infinity)
        flow.add_edge((v, "out"), (u, "in"), capacity=infinity)
    value, (left, right) = nx.minimum_cut(flow, source, sink)
    selected = tuple(v for v in instance.candidates if (v, "in") in left and (v, "out") in right)
    cert = verify(instance, selected)

    if not cert.feasible or value != len(selected):
        raise ArithmeticError("Invalid cut certificate")

    return Solution(selected, "binary_min_cut", "exact", True, cert.method, optimal=True,
                    diagnostics={"cut_value": int(value)})


def exact_solver(instance, max_candidates=20, *, method="auto"):
    if method not in {"auto", "enumeration", "min_cut"}:
        raise ValueError("Unknown exact solver method")

    if method == "min_cut" or (method == "auto" and instance.binary):
        return binary_min_cut(instance)

    if len(instance.candidates) > max_candidates:
        raise ValueError("Exact enumeration candidate limit exceeded")

    checked = 0
    for size in range(len(instance.candidates) + 1):
        for subset in combinations(instance.candidates, size):
            checked += 1
            cert = verify(instance, subset)
            if cert.feasible:
                return Solution(subset, "exact", "exact", True, cert.method,
                                independent_equilibrium(instance, subset), optimal=True,
                                diagnostics={"subsets_checked": checked})
    raise AssertionError("U must be feasible")
