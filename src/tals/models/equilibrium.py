"""Direct equilibrium solvers in exact or double precision arithmetic."""
from fractions import Fraction
import numpy as np
from scipy.linalg import solve
from scipy.sparse.linalg import spsolve
from .laplacian import grounded, rhs
from tals.validation.exact_arithmetic import exact_solve


def equilibrium(instance, selected=(), arithmetic="exact", *, complement=False, sparse=False):
    s = instance.leaders(selected)
    f = instance.followers(s)

    if arithmetic not in {"exact", "float"}:
        raise ValueError("arithmetic must be exact or float")

    cast = Fraction if arithmetic == "exact" else float
    result = {v: cast(int(v in (instance.s0 if complement else s))) for v in instance.graph}

    if not f:
        return result

    b = rhs(instance, f, instance.s0 if complement else s)

    if not b.any():
        return result

    use_sparse = sparse and arithmetic == "float"
    a = grounded(instance, f, sparse=use_sparse)

    if arithmetic == "exact":
        values = exact_solve(a, b)
    elif use_sparse:
        values = spsolve(a.astype(float), b.astype(float))
    else:
        values = solve(a.astype(float), b.astype(float), assume_a="pos")

    if arithmetic == "float" and not np.all(np.isfinite(values)):
        raise ArithmeticError("Nonfinite equilibrium")

    result.update(zip(f, values, strict=True))

    return result
