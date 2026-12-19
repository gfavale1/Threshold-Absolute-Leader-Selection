from fractions import Fraction as F
import networkx as nx
from tals import TALSInstance, verify
from tals.generators.counterexamples import triangle_example, exponential_deficit, path_example
from tals.models.equilibrium import equilibrium
from tals.validation.approximation import ratio, wolsey_parameters
from tals import optimized_greedy, exact_solver


def test_binary_false_even_with_all_ones():
    i=exponential_deficit(45)
    assert not verify(i,['a'],{v:1.0 for v in i.graph}).feasible
    assert verify(i,['a',1]).feasible


def test_fractional_rounded_equality():
    i=triangle_example(100)
    x=equilibrium(i,['a'],'float')
    assert x['b']==0.5
    assert not verify(i,['a'],x).feasible
    assert verify(i,['a','b']).feasible


def test_residual_enclosure():
    i=TALSInstance(nx.path_graph(3),{0},{1:'1/3',2:1})
    x=equilibrium(i,[2],'float')
    cert=verify(i,[2],x)
    assert cert.feasible and cert.method=='rational_residual_enclosure'
    assert cert.error_bound==0
    bad=verify(i,[],{0:0.0,1:0.1,2:0.1})
    assert not bad.feasible


def test_wolsey():
    i=path_example(True)
    s=optimized_greedy(i)
    optimum=exact_solver(i)
    assert ratio(s,optimum)==F(3,2)
    p=wolsey_parameters(i,s)
    assert p['k2']==8 and p['k3']==10
    assert p['bound']>=1.5
