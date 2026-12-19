from fractions import Fraction
import networkx as nx
import pytest
from tals import TALSInstance, optimized_greedy, reference_greedy, exact_solver
from tals.utils.graph_io import instance_dict, from_dict, instance_hash


@pytest.mark.parametrize("g", [nx.Graph(), nx.empty_graph(2), nx.DiGraph([(0, 1)]), nx.MultiGraph([(0, 1)]), nx.Graph([(0, 0), (0, 1)])])
def test_invalid_topology(g):
    with pytest.raises(ValueError):
        TALSInstance(g, frozenset({0}), {1: '1/2'})


@pytest.mark.parametrize("s0,t", [(set(), {0: 0, 1: 1}), ({2}, {0: 0, 1: 1}), ({0}, {}), ({0}, {1: '3/2'}), ({0}, {1: '-1/3'})])
def test_invalid_instance(s0, t):
    with pytest.raises(ValueError):
        TALSInstance(nx.path_graph(2), s0, t)


def test_rational_and_copy():
    g = nx.path_graph(3)
    i = TALSInstance(g, {0}, {1: '0.5', 2: Fraction(1, 3)})
    g.remove_edge(0, 1)
    assert nx.is_connected(i.graph)
    assert i.thresholds[1] == Fraction(1, 2)
    with pytest.raises(nx.NetworkXError):
        i.graph.add_edge(0, 2)
    with pytest.raises(TypeError):
        TALSInstance(nx.path_graph(2), {0}, {1: 0.5})
    with pytest.raises(ValueError):
        i.leaders([0])
    assert instance_hash(i) == instance_hash(from_dict(instance_dict(i)))


@pytest.mark.parametrize("size", [1, 3])
def test_empty_candidate_set(size):
    i = TALSInstance(nx.path_graph(size), set(range(size)), {})
    for solver in (reference_greedy, optimized_greedy, exact_solver):
        s = solver(i)
        assert s.feasible and s.cardinality == 0


def test_all_zero_thresholds():
    i = TALSInstance(nx.path_graph(4), {0}, {1: 0, 2: 0, 3: 0})
    assert exact_solver(i).cardinality == 0
    assert optimized_greedy(i).cardinality == 0
    assert optimized_greedy(i, 'float').cardinality == 0


def test_deterministic_tie():
    g=nx.Graph([('s','z'),('s',2),('s',1)])
    i=TALSInstance(g,{'s'},{'z':1,2:1,1:1})
    assert reference_greedy(i).selected==(1,2,'z')
    assert optimized_greedy(i).selected==(1,2,'z')
