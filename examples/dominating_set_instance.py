import networkx as nx
from tals import optimized_greedy, exact_solver
from tals.reductions.dominating_set import dominating_set_instance, is_dominating_set

h = nx.path_graph(5)
i = dominating_set_instance(h)
s = optimized_greedy(i)
assert is_dominating_set(h, s.selected)
print(len(i.graph), s.selected, exact_solver(i).selected)
