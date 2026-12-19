"""Unweighted Laplacians; use grounded matrices without allocating |V|²."""
import numpy as np
import networkx as nx
from scipy.sparse import csr_matrix


def laplacian(instance, sparse=True):
    mat = nx.laplacian_matrix(instance.graph, nodelist=list(instance.graph))
    return csr_matrix(mat) if sparse else mat.toarray()


def grounded(instance, followers, sparse=False):
    f = tuple(followers)
    index = {v: i for i, v in enumerate(f)}
    rows, cols, values = [], [], []

    for i, v in enumerate(f):
        rows.append(i)
        cols.append(i)
        values.append(instance.graph.degree(v))
        for w in instance.graph[v]:
            if w in index:
                rows.append(i)
                cols.append(index[w])
                values.append(-1)

    matrix = csr_matrix((values, (rows, cols)), shape=(len(f), len(f)), dtype=np.int64)

    return matrix if sparse else matrix.toarray()


def rhs(instance, followers, boundary):
    b = set(boundary)

    return np.array([sum(w in b for w in instance.graph[v]) for v in followers], dtype=np.int64)
