"""Rational threshold distributions; no conversion from binary floats."""
from fractions import Fraction
import random
from tals.instance import node_key, rational


def thresholds(nodes, distribution="constant", seed=0, **params):
    rng = random.Random(seed)
    nodes = sorted(nodes, key=node_key)

    if distribution == "constant":
        return {v: rational(params["value"]) for v in nodes}

    if distribution == "binary":
        p = rational(params["p_one"])
        return {v: Fraction(int(rng.randrange(p.denominator) < p.numerator)) for v in nodes}

    if distribution == "uniform_grid":
        denominator = params["denominator"]

        if type(denominator) is not int or denominator < 1:
            raise ValueError("Positive integer denominator required")
        return {v: Fraction(rng.randrange(denominator + 1), denominator) for v in nodes}

    if distribution == "choices":
        values = [rational(v) for v in params["values"]]
        return {v: rng.choice(values) for v in nodes}

    raise ValueError("Unknown threshold distribution")
