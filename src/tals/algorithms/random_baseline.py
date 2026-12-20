"""Seeded random-order feasible baseline; not a greedy approximation claim."""
import random
from tals.validation.feasibility import verify
from tals.solution import Solution


def random_baseline(instance, seed=0):
    order = list(instance.candidates)
    random.Random(seed).shuffle(order)
    selected = []

    for w in order:
        if verify(instance, selected).feasible:
            break
        selected.append(w)

    cert = verify(instance, selected)

    return Solution(tuple(selected), "random", "exact", cert.feasible, cert.method,
                    diagnostics={"seed": seed})
