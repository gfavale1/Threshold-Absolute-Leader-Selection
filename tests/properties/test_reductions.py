from fractions import Fraction as F
import networkx as nx
import pytest
from conftest import subsets
from tals.reductions.vertex_cover import vertex_cover_instance,is_vertex_cover
from tals.reductions.dominating_set import dominating_set_instance,is_dominating_set
from tals import verify, exact_solver, optimized_greedy
from tals.objectives.deficit import deficit


@pytest.mark.parametrize('graph',[nx.path_graph(3),nx.cycle_graph(4),nx.complete_graph(4),nx.star_graph(4)])
@pytest.mark.parametrize('kind',['vc','ds'])
def test_every_subset(graph,kind):
    if kind=='vc':
        instance=vertex_cover_instance(graph)
        checker=is_vertex_cover
        assert len(instance.graph)==len(graph)+2*graph.number_of_edges()
        assert instance.graph.number_of_edges()==3*graph.number_of_edges()
    else:
        instance=dominating_set_instance(graph)
        checker=is_dominating_set
        delta=max(dict(graph.degree()).values())
        m=2*delta**2+1
        assert len(instance.graph)==len(graph)*(m+1)
        assert instance.target<=F(len(graph),2*m)
    optimum=None
    for s in subsets(tuple(graph)):
        actual=verify(instance,s).feasible
        assert actual==checker(graph,s)
        if actual and optimum is None:
            optimum=len(s)
        if kind=='ds' and not actual:
            assert deficit(instance,s)>=F(1,2*m*(m+delta))
    assert exact_solver(instance).cardinality==optimum
    assert checker(graph,optimized_greedy(instance).selected)
