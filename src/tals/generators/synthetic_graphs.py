"""Seeded connected simple graph families; rejection is explicit and bounded."""
import random
import networkx as nx


def synthetic_graph(family, n, seed=0, **params):
    if type(n) is not int or n < 2:
        raise ValueError("n must be >= 2")

    rng = random.Random(seed)

    if family in {"path", "cycle", "complete", "star", "tree", "grid"}:
        if params:
            raise ValueError("Unexpected parameters for structured graph")
        if family == "path":
            return nx.path_graph(n)
        if family == "cycle":
            return nx.cycle_graph(n)
        if family == "complete":
            return nx.complete_graph(n)
        if family == "star":
            return nx.star_graph(n - 1)
        if family == "tree":
            return nx.random_labeled_tree(n, seed=seed)

        # Rectangular grid truncated row-major, remaining vertices stay connected.
        cols = max(1, int(n**0.5))
        g = nx.Graph()
        g.add_nodes_from(range(n))

        for i in range(n):
            if i % cols and i - 1 >= 0:
                g.add_edge(i, i - 1)
            if i >= cols:
                g.add_edge(i, i - cols)

        return g
    for _ in range(100):
        trial = rng.randrange(2**32)
        if family == "erdos_renyi":
            g = nx.gnp_random_graph(n, seed=trial, **params)
        elif family == "barabasi_albert":
            g = nx.barabasi_albert_graph(n, seed=trial, **params)
        elif family == "watts_strogatz":
            g = nx.watts_strogatz_graph(n, seed=trial, **params)
        elif family == "stochastic_block":
            blocks = params["blocks"]
            sizes = [n // blocks + int(i < n % blocks) for i in range(blocks)]
            p = [[params["p_in"] if i == j else params["p_out"] for j in range(blocks)] for i in range(blocks)]
            g = nx.stochastic_block_model(sizes, p, seed=trial)
        else:
            raise ValueError(f"Unknown graph family {family}")

        if nx.is_connected(g):
            return g

    raise ValueError("No connected sample after 100 attempts; adjust parameters")
