"""Convert registered edge lists to canonical, unweighted connected graph JSON."""
import argparse
import gzip
import json
from pathlib import Path
import networkx as nx
from datasets.download import ROOT, manifest, sha256
from tals.utils.logging import write_json


def preprocess(row, raw_dir=ROOT / "datasets/raw", processed_dir=ROOT / "datasets/processed"):
    source = Path(raw_dir) / row["id"] / row["filename"]

    if sha256(source) != row["sha256"]:
        raise ValueError("Raw dataset checksum mismatch")

    opener = gzip.open if row["format"] == "edgelist.gz" else open
    delimiter = {"whitespace": None, "comma": ",", "tab": "\t"}[row["delimiter"]]
    g = nx.Graph()
    loops, duplicates = 0, 0

    with opener(source, "rt", encoding="utf-8") as f:
        for number, line in enumerate(f, 1):
            if number <= int(row["skip_rows"]) or not line.strip() or line.lstrip().startswith(("#", "%")):
                continue
            parts = [s.strip() for s in line.strip().split(delimiter)]
            if len(parts) != 2 or not all(parts):
                raise ValueError(f"Expected exactly two endpoints at line {number}")
            u, v = parts
            g.add_nodes_from((u, v))
            if u == v:
                loops += 1
                continue
            duplicates += int(g.has_edge(u, v))
            g.add_edge(u, v)

    if not len(g):
        raise ValueError("Empty graph")

    original_n = len(g)
    original_edges = g.number_of_edges()

    if not nx.is_connected(g):
        if row["component_policy"] == "reject":
            raise ValueError("Disconnected graph; choose a documented component policy")
        component = min(nx.connected_components(g), key=lambda s: (-len(s), sorted(s)))
        g = g.subgraph(component).copy()

    nodes = sorted(g)
    mapping = {v: i for i, v in enumerate(nodes)}
    output = Path(processed_dir) / f"{row['id']}.json"
    write_json(output, {"schema": "tals_graph_v1", "id": row["id"], "nodes": list(range(len(nodes))),
                        "edges": sorted([sorted((mapping[u], mapping[v])) for u, v in g.edges]),
                        "original_labels": nodes, "source_sha256": row["sha256"],
                        "license": row["license"], "source_note": row["source_note"],
                        "preprocessing": {"original_nodes": original_n, "original_edges": original_edges,
                                          "retained_nodes": len(nodes), "loops_removed": loops,
                                          "duplicates_removed": duplicates, "component_policy": row["component_policy"],
                                          "format": row["format"], "delimiter": row["delimiter"],
                                          "skip_rows": int(row["skip_rows"])}})
    return output


def load_graph(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))

    if data.get("schema") != "tals_graph_v1":
        raise ValueError("Unsupported graph schema")

    g = nx.Graph()
    g.add_nodes_from(data["nodes"])

    for u, v in data["edges"]:
        if u not in g or v not in g or u == v or g.has_edge(u, v):
            raise ValueError("Invalid processed edge")
        g.add_edge(u, v)

    if not len(g) or not nx.is_connected(g):
        raise ValueError("Processed graph must be connected")

    return g


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--manifest", default=ROOT / "datasets/manifest.csv")
    p.add_argument("--id", action="append")
    p.add_argument("--raw-dir", default=ROOT / "datasets/raw")
    p.add_argument("--processed-dir", default=ROOT / "datasets/processed")
    args = p.parse_args()
    rows = manifest(args.manifest)

    if not rows:
        p.error("Manifest is empty")

    for key in args.id or sorted(rows):
        print(preprocess(rows[key], args.raw_dir, args.processed_dir))


if __name__ == "__main__":
    main()
