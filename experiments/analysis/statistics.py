"""Descriptive statistics only; retain missing values and failure counts."""
from fractions import Fraction
import math
from statistics import mean, median, stdev


def summarize(values):
    vals = [float(Fraction(v)) for v in values if v is not None]

    if not vals:
        return {"count": 0, "mean": None, "median": None, "sd": None, "min": None, "max": None}

    if not all(math.isfinite(v) for v in vals):
        raise ValueError("Nonfinite metric")

    return {"count": len(vals), "mean": mean(vals), "median": median(vals),
            "sd": stdev(vals) if len(vals) > 1 else None, "min": min(vals), "max": max(vals)}
