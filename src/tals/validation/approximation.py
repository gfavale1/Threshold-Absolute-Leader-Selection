"""Instance-dependent bounds; never infer a theorem from finite tests."""
from fractions import Fraction
import math
from tals.objectives.threshold_coverage import marginal


def ratio(solution, optimum):
    if not solution.feasible or not optimum.feasible or not optimum.optimal:
        raise ValueError("A feasible solution and certified optimum are required")
    if optimum.cardinality == 0:
        return None  # undefined 0/0
    return Fraction(solution.cardinality, optimum.cardinality)


def wolsey_parameters(instance, solution):
    if not solution.exact_choices or not solution.feasible:
        raise ValueError("Wolsey applies to exact greedy choices")
    if not solution.trace:
        return None
    first = {v: marginal(instance, (), v) for v in instance.candidates}
    selected = set()
    k1 = Fraction(1)
    for step in solution.trace:
        for v in instance.followers(selected):
            gain = marginal(instance, selected, v)
            if gain > 0:
                k1 = max(k1, first[v] / gain)
        selected.add(step.node)
    k2 = solution.trace[0].gain / solution.trace[-1].gain
    k3 = instance.target / solution.trace[-1].gain
    small = min(k1, k2, k3)
    return {"k1": k1, "k2": k2, "k3": k3,
            "bound": 1 + math.log(small.numerator) - math.log(small.denominator)}
