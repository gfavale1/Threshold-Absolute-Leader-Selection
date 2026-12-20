import networkx as nx
import pytest
from tals.generators.synthetic_graphs import synthetic_graph
from tals.generators.leader_sets import leader_set
from tals.generators.thresholds import thresholds


@pytest.mark.parametrize('family,params',[('path',{}),('cycle',{}),('complete',{}),('star',{}),('tree',{}),('grid',{}),('erdos_renyi',{'p':0.5}),('barabasi_albert',{'m':2}),('watts_strogatz',{'k':4,'p':0.2}),('stochastic_block',{'blocks':3,'p_in':0.8,'p_out':0.4})])
def test_seeded_generators(family,params):
    a=synthetic_graph(family,12,17,**params)
    b=synthetic_graph(family,12,17,**params)
    assert len(a)==12 and nx.is_connected(a)
    assert set(a.edges)==set(b.edges)
    for strategy in ('first','random','highest_degree','lowest_degree'):
        s=leader_set(a,3,strategy,42)
        assert len(s)==3 and s==leader_set(b,3,strategy,42)
    for distribution,settings in [('constant',{'value':'1/3'}),('binary',{'p_one':'1/3'}),('uniform_grid',{'denominator':3}),('choices',{'values':['0','1/3','1']})]:
        t=thresholds(a,distribution,10,**settings)
        assert t==thresholds(b,distribution,10,**settings)
        assert all(0<=v<=1 for v in t.values())
