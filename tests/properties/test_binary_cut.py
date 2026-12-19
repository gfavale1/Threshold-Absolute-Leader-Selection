import networkx as nx
import pytest
from tals import TALSInstance, exact_solver, verify
from tals.generators.thresholds import thresholds


@pytest.mark.parametrize('seed',range(8))
def test_min_cut_against_enumeration(seed):
    g=nx.gnp_random_graph(7,0.4,seed=seed)
    nx.add_path(g,range(7))
    i=TALSInstance(g,{0,6},thresholds(range(1,6),'binary',seed,p_one='1/2'))
    cut=exact_solver(i)
    brute=exact_solver(i,method='enumeration')
    assert cut.cardinality==brute.cardinality
    assert verify(i,cut.selected).feasible


def test_all_unit():
    g=nx.path_graph(7)
    i=TALSInstance(g,{2,5},{v:1 for v in g if v not in {2,5}})
    assert set(exact_solver(i).selected)=={1,3,4,6}
