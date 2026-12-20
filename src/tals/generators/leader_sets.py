"""Deterministic or seeded choices of fixed zero leaders."""
import random
from tals.instance import node_key


def leader_set(graph, count, strategy="random", seed=0):
    if type(count) is not int or not 1 <= count <= len(graph):
        raise ValueError("Invalid zero leader count")

    nodes = sorted(graph, key=node_key)

    if strategy == "random":
        return frozenset(random.Random(seed).sample(nodes, count))

    if strategy == "highest_degree":
        return frozenset(sorted(nodes, key=lambda v: -graph.degree(v))[:count])

    if strategy == "lowest_degree":
        return frozenset(sorted(nodes, key=lambda v: graph.degree(v))[:count])

    if strategy == "first":
        return frozenset(nodes[:count])

    raise ValueError("Unknown leader strategy")
