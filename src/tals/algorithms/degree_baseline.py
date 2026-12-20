"""Static descending degree baseline with deterministic ties."""
from tals.validation.feasibility import verify
from tals.solution import Solution


def degree_baseline(instance):
    selected = []

    for w in sorted(instance.candidates, key=lambda v: -instance.graph.degree(v)):
        if verify(instance, selected).feasible:
            break
        selected.append(w)

    cert = verify(instance, selected)

    return Solution(tuple(selected), "degree", "exact", cert.feasible, cert.method)
