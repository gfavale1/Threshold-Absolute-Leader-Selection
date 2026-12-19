"""Exact rational linear algebra using integer-domain SymPy operations."""
from fractions import Fraction
import numpy as np
from sympy import Matrix, ZZ
from sympy.polys.matrices import DomainMatrix


def _domain_matrix(a):
    return DomainMatrix.from_Matrix(Matrix(np.asarray(a).tolist())).convert_to(ZZ)


def exact_solve(a, b):
    if len(b) == 0:
        return np.empty(0, dtype=object)

    aa = _domain_matrix(a)
    bb = DomainMatrix.from_Matrix(Matrix([int(v) for v in b])).convert_to(ZZ)
    numerator, denominator = aa.solve_den(bb)

    return np.array([Fraction(int(v), int(denominator)) for v in numerator.to_Matrix()], dtype=object)


def exact_inverse(a):
    if len(a) == 0:
        return np.empty((0, 0), dtype=object)

    numerator, denominator = _domain_matrix(a).inv_den()

    return np.array([[Fraction(int(v), int(denominator)) for v in row]
                     for row in numerator.to_Matrix().tolist()], dtype=object)
