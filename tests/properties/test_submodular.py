from fractions import Fraction as F
import networkx as nx
import pytest
from conftest import subsets
from tals import TALSInstance
from tals.models.equilibrium import equilibrium
from tals.objectives.threshold_coverage import coverage
from tals.objectives.deficit import deficit
from tals.generators.thresholds import thresholds
from tals import reference_greedy, optimized_greedy


@pytest.mark.parametrize('seed',range(5))
def test_exhaustive_properties(seed):
    g=nx.gnp_random_graph(6,0.65,seed=seed)
    nx.add_path(g,range(6))
    i=TALSInstance(g,{0},thresholds(range(1,6),'uniform_grid',seed,denominator=5))
    states=list(subsets(i.candidates))
    opinions={s:equilibrium(i,s) for s in states}
    f={s:coverage(i,s,opinions=opinions[s]) for s in states}
    for a in states:
        assert f[a]+deficit(i,a,opinions=opinions[a])==i.target
        for b in states:
            if not a<=b:
                continue
            assert f[a]<=f[b]
            assert all(opinions[a][v]<=opinions[b][v] for v in g)
            for w in set(i.candidates)-b:
                assert f[a|{w}]-f[a]>=f[b|{w}]-f[b]>=0
    assert f[frozenset()]==0 and f[frozenset(i.candidates)]==i.target
    a,b=reference_greedy(i),optimized_greedy(i)
    assert a.selected==b.selected
    assert [s.gain for s in a.trace]==[s.gain for s in b.trace]
    assert sum((s.gain for s in a.trace),F(0))==i.target
