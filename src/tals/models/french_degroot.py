"""Dirichlet equilibrium and an independent harmonic residual evaluator."""
from .equilibrium import equilibrium


def harmonic_residual(instance, selected, opinions):
    """Return L_FF x_F + L_FS x_S, without constructing a matrix."""
    return {v: instance.graph.degree(v) * opinions[v] - sum(opinions[w] for w in instance.graph[v])
            for v in instance.followers(selected)}


def steady_state(instance, selected=(), arithmetic="exact"):
    return equilibrium(instance, selected, arithmetic)
