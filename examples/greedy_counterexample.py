import argparse
from tals import optimized_greedy, exact_solver
from tals.generators.counterexamples import greedy_lower_bound

p = argparse.ArgumentParser()
p.add_argument("--k", type=int, default=4)
a = p.parse_args()
i = greedy_lower_bound(a.k)
s, opt = optimized_greedy(i), exact_solver(i)
print({"n": len(i.graph), "greedy": s.cardinality, "optimum": opt.cardinality, "selected": s.selected})
assert s.cardinality == a.k + 1 and opt.cardinality == 3
