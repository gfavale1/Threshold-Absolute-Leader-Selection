from fractions import Fraction as F
from itertools import permutations
import numpy as np
import pytest
from tals.generators.counterexamples import path_example
from tals.models.green_matrix import GreenState
from tals.models.equilibrium import equilibrium
from tals.models.laplacian import grounded
from tals.validation.exact_arithmetic import exact_inverse


@pytest.mark.parametrize("order", list(permutations((1,2,3))))
def test_all_rank_one_orders(order):
    i = path_example()
    s = GreenState.initialize(i)
    assert np.array_equal(s.gamma, np.array([[F(3,4),F(1,2),F(1,4)],[F(1,2),F(1),F(1,2)],[F(1,4),F(1,2),F(3,4)]], dtype=object))
    selected = []
    for v in order:
        idx = s.followers.index(v)
        before = s.opinions(i, selected)
        delta = s.increments(idx)
        direct = equilibrium(i, [*selected,v])
        assert all(before[u]+d == direct[u] for u,d in zip(s.followers,delta,strict=True))
        s.promote(idx)
        selected.append(v)
        assert s.opinions(i, selected) == direct
        assert np.array_equal(s.gamma, exact_inverse(grounded(i,s.followers)))


def test_float_green():
    i=path_example()
    s=GreenState.initialize(i,'float')
    s.promote(1)
    assert np.allclose(s.gamma, np.linalg.inv(grounded(i,s.followers)))
    assert s.opinions(i,[2]) == pytest.approx({0:0,1:0.5,2:1,3:0.5,4:0})
