import networkx as nx
from tals import TALSInstance, optimized_greedy, verify

instance = TALSInstance(nx.path_graph(4), {0}, {1: "1/2", 2: "2/3", 3: 1})
solution = optimized_greedy(instance)

print(solution.selected, verify(instance, solution.selected))
