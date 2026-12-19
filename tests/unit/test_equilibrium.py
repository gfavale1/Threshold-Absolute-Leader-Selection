from fractions import Fraction as F
import numpy as np
import pytest
from tals.generators.counterexamples import path_example
from tals.models.laplacian import laplacian, grounded
from tals.models.equilibrium import equilibrium
from tals.models.french_degroot import harmonic_residual
from tals.validation.feasibility import independent_equilibrium


@pytest.mark.parametrize("selected,expected", [([], (0,0,0)), ([1], (1,F(2,3),F(1,3))), ([2], (F(1,2),1,F(1,2))), ([3], (F(1,3),F(2,3),1)), ([1,2],(1,1,F(1,2))), ([1,3],(1,1,1)), ([2,3],(F(1,2),1,1)), ([1,2,3],(1,1,1))])
def test_path_table(selected, expected):
    i = path_example()
    x = equilibrium(i, selected)
    assert tuple(x[v] for v in i.candidates) == expected
    assert x == independent_equilibrium(i, selected)
    assert all(r == 0 for r in harmonic_residual(i, selected, x).values())
    for sparse in (True, False):
        y = equilibrium(i, selected, 'float', sparse=sparse)
        assert max(abs(float(x[v]) - y[v]) for v in x) < 1e-12


def test_laplacian():
    i = path_example()
    l = laplacian(i, False)
    assert np.all(l.sum(axis=1) == 0)
    expected = [[2,-1,0],[-1,2,-1],[0,-1,2]]
    assert np.array_equal(grounded(i, i.candidates), expected)
    assert np.array_equal(grounded(i, i.candidates, sparse=True).toarray(), expected)
