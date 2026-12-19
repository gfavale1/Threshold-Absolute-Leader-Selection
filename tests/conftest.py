"""Shared exact enumeration helpers."""
from itertools import combinations


def subsets(nodes):
    for i in range(len(nodes) + 1):
        yield from (frozenset(s) for s in combinations(nodes, i))
