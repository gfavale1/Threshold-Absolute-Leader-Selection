from tals import reference_greedy, optimized_greedy, exact_solver
from tals.generators.counterexamples import path_example

for nonuniform in (False, True):
    instance = path_example(nonuniform)
    print(nonuniform, reference_greedy(instance).selected,
          optimized_greedy(instance).selected, exact_solver(instance).selected)
