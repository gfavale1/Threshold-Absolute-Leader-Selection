from fractions import Fraction as F
import pytest
from tals import reference_greedy, optimized_greedy, exact_solver, verify, equilibrium
from tals.generators import counterexamples as ce
from tals.objectives.deficit import deficit


@pytest.mark.parametrize('nonuniform',[False,True])
def test_path_greedy(nonuniform):
    i=ce.path_example(nonuniform)
    a,b=reference_greedy(i),optimized_greedy(i)
    assert a.selected==b.selected
    assert a.cardinality==(3 if nonuniform else 1)
    assert exact_solver(i).cardinality==(2 if nonuniform else 1)


@pytest.mark.parametrize('p',[10,60,200])
def test_arbitrary_precision(p):
    tri=ce.triangle_example(p)
    assert deficit(tri,['a'])==F(1,2**p)
    for solver in (reference_greedy,optimized_greedy):
        s=solver(tri)
        assert s.selected==('a','b') and s.trace[-1].gain==F(1,2**p)
        numerical=solver(tri,'float')
        assert numerical.cardinality==2 and numerical.feasible and not numerical.exact_choices
    scaling=ce.scaling_example(p)
    assert deficit(scaling,['a'])==F(1,2**p)
    assert optimized_greedy(scaling).cardinality==2


@pytest.mark.parametrize('m',[5,20,45])
def test_exponentially_small_binary_deficit(m):
    i=ce.exponential_deficit(m)
    d=deficit(i,['a'])
    assert 0<d<=F(2,3)**m
    assert not verify(i,['a']).feasible
    s=optimized_greedy(i)
    assert s.selected[0]=='a' and s.cardinality==2 and s.trace[-1].gain==d
    assert exact_solver(i).cardinality==2
    assert optimized_greedy(i,'float').feasible


@pytest.mark.parametrize('k',[2,3,4,5,6])
def test_lower_bound_family(k):
    i=ce.greedy_lower_bound(k)
    assert len(i.graph)==3*k*(k+1)+3
    assert i.target==k+1
    assert exact_solver(i).cardinality==3
    assert verify(i,['a','b','c']).feasible
    s=optimized_greedy(i)
    assert s.cardinality==k+1 and s.selected[0]=='c'
    assert not {'a','b'}&set(s.selected)
    assert len({v.split('_')[0] for v in s.selected[1:]})==k
    y=equilibrium(i,['c'],complement=True)
    lambdas=ce.path_weights(k)
    for j,value in enumerate(lambdas,1):
        assert y[f'p{j}_{2*j}']==value*(y['a']+y['b'])
    assert all(b<=a/4 for a,b in zip(lambdas,lambdas[1:]))
    if k<=4:
        assert reference_greedy(i).selected==s.selected
    numerical=optimized_greedy(i,'float')
    assert numerical.feasible and verify(i,numerical.selected).feasible
