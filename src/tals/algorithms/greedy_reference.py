"""Reference greedy: solve a fresh grounded system for every candidate."""
import math
import numpy as np
from tals.models.equilibrium import equilibrium
from tals.objectives.deficit import complementary_deficits, sum_values
from tals.validation.feasibility import verify
from tals.solution import Solution, Step


def _evaluate(instance, selected, arithmetic):
    y = equilibrium(instance, selected, arithmetic, complement=True, sparse=(arithmetic == "float"))
    f = instance.followers(selected)
    d = complementary_deficits(instance, f, [y[v] for v in f], arithmetic)
    x = {v: 1 - value for v, value in y.items()}

    return x, dict(zip(f, d, strict=True))


def reference_greedy(instance, arithmetic="exact", *, initial=()):
    if arithmetic not in {"exact", "float"}:
        raise ValueError("Unknown arithmetic")

    selected = list(initial)
    instance.leaders(selected)

    if len(selected) != len(set(selected)):
        raise ValueError("Duplicate initial leaders")

    trace = []
    mode, fallbacks = arithmetic, 0

    while True:
        try:
            x, old = _evaluate(instance, selected, mode)
            cert = verify(instance, selected, x if mode == "float" else None) if mode == "float" else None
            done = cert.feasible if cert is not None else not any(old.values())

            if done:
                break

            scores = []

            for w in instance.followers(selected):
                _, new = _evaluate(instance, [*selected, w], mode)
                scores.append((w, sum_values((d - new.get(v, 0) for v, d in old.items()), mode)))

            if mode == "float" and any(not math.isfinite(g) or g < 0 for _, g in scores):
                raise ArithmeticError("Unreliable numerical gains")

            w, gain = max(scores, key=lambda pair: pair[1])

            if not gain > 0:
                raise ArithmeticError("No positive numerical gain on an infeasible state")

        except (ArithmeticError, FloatingPointError, ValueError, RuntimeError, np.linalg.LinAlgError):
            if mode != "float":
                raise
            mode, fallbacks = "exact", fallbacks + 1
            continue

        trace.append(Step(w, gain, mode, sum_values(old.values(), mode)))
        selected.append(w)
    cert = verify(instance, selected)

    if not cert.feasible:
        raise ArithmeticError("Independent verification failed")

    return Solution(tuple(selected), "reference", arithmetic, True, cert.method, x, trace,
                    exact_choices=(arithmetic == "exact" and not initial), fallbacks=fallbacks)
