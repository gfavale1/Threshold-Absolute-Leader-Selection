"""Optimized greedy using the rank-one Green formulas.

Exact is the canonical algorithm. Float is a separately labelled variant;
certification of termination does not certify its ranking of marginal gains.
"""
import numpy as np
from tals.models.green_matrix import GreenState
from tals.objectives.deficit import complementary_deficits, sum_values
from tals.validation.feasibility import verify
from tals.algorithms.greedy_reference import reference_greedy
from tals.solution import Solution, Step


def optimized_greedy(instance, arithmetic="exact"):
    if arithmetic not in {"exact", "float"}:
        raise ValueError("Unknown arithmetic")
    selected, trace = [], []
    try:
        state = GreenState.initialize(instance, arithmetic)
        while True:
            x = state.opinions(instance, selected)
            d = complementary_deficits(instance, state.followers, state.y, arithmetic)
            if arithmetic == "float":
                done = verify(instance, selected, x).feasible
            else:
                done = not any(d)
            if done:
                break
            gains = []
            for i in range(len(state.followers)):
                delta = state.increments(i)
                if arithmetic == "float" and (not np.all(np.isfinite(delta)) or np.any(delta < 0)):
                    raise ArithmeticError("Unreliable numerical increment")
                gains.append(sum_values((min(di, inc) for di, inc in zip(d, delta, strict=True)), arithmetic))
            i = max(range(len(gains)), key=gains.__getitem__)
            if not gains[i] > 0:
                raise ArithmeticError("No positive gain on an infeasible state")
            node = state.followers[i]
            step = Step(node, gains[i], arithmetic, sum_values(d, arithmetic))
            state.promote(i)
            selected.append(node)
            trace.append(step)
        cert = verify(instance, selected)
        if not cert.feasible:
            raise ArithmeticError("Independent verification failed")
        return Solution(tuple(selected), "optimized", arithmetic, True, cert.method, x, trace,
                        exact_choices=(arithmetic == "exact"))
    except (ArithmeticError, FloatingPointError, ValueError, np.linalg.LinAlgError) as exc:
        if arithmetic != "float":
            raise
        tail = reference_greedy(instance, "exact", initial=selected)
        return Solution(tail.selected, "optimized", arithmetic, True, tail.certificate,
                        tail.opinions, trace + tail.trace, exact_choices=False, fallbacks=1,
                        diagnostics={"fallback_reason": str(exc)})


greedy = optimized_greedy
