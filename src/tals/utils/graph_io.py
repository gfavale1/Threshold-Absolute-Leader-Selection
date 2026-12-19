"""Portable JSON instances, with explicit rational thresholds and node labels."""
import json
from pathlib import Path
import hashlib
import networkx as nx
from tals.instance import TALSInstance, node_key


def instance_dict(instance):
    return {"schema": 1, "name": instance.name, "nodes": list(instance.graph),
            "edges": [list(e) for e in sorted((tuple(sorted(e, key=node_key)) for e in instance.graph.edges),
                                              key=lambda e: tuple(map(node_key, e)))],
            "s0": sorted(instance.s0, key=node_key),
            "thresholds": [[v, str(t)] for v, t in instance.thresholds.items()]}


def from_dict(data):
    if data.get("schema") != 1:
        raise ValueError("Unsupported instance schema")

    g = nx.Graph()
    g.add_nodes_from(data["nodes"])
    if len(g) != len(data["nodes"]):
        raise ValueError("Duplicate nodes")

    for u, v in data["edges"]:
        if u not in g or v not in g or g.has_edge(u, v):
            raise ValueError("Invalid or duplicate edge")
        g.add_edge(u, v)

    t = dict(data["thresholds"])

    if len(t) != len(data["thresholds"]):
        raise ValueError("Duplicate threshold keys")

    return TALSInstance(g, frozenset(data["s0"]), t, data.get("name", "instance"))


def write_instance(instance, path):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(instance_dict(instance), indent=2) + "\n", encoding="utf-8")


def read_instance(path):
    return from_dict(json.loads(Path(path).read_text(encoding="utf-8")))


def instance_hash(instance):
    return hashlib.sha256(json.dumps(instance_dict(instance), sort_keys=True, separators=(",", ":")).encode()).hexdigest()
