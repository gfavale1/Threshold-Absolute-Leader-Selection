"""Strict schema validation and expansion of YAML configurations."""
from pathlib import Path
from itertools import product
import yaml
from tals.instance import rational
from tals.utils.random_state import derive_seed
from datasets.download import manifest, ROOT, sha256
from datasets.preprocess import load_graph
import json

GRAPH_PARAMS = {"path": set(), "cycle": set(), "complete": set(), "star": set(), "tree": set(), "grid": set(),
                "erdos_renyi": {"p"}, "barabasi_albert": {"m"}, "watts_strogatz": {"k", "p"},
                "stochastic_block": {"blocks", "p_in", "p_out"}}
THEORY = {"path_example": 0, "path_nonuniform": 0, "scaling": 1, "triangle": 2,
          "exponential_deficit": 5, "greedy_lower_bound": 2}
ALGORITHMS = {"reference", "optimized", "exact", "random", "degree"}


def require(condition, msg):
    if not condition:
        raise ValueError(msg)


def keys(data, expected, label):
    require(isinstance(data, dict) and set(data) == set(expected), f"Invalid fields for {label}: expected {sorted(expected)}")


def integer(value, minimum=0):
    return type(value) is int and value >= minimum


def probability(v):
    return type(v) in (float, int) and 0 <= v <= 1


def validate_graph(family, sizes, params):
    require(family in GRAPH_PARAMS, f"Unknown family {family}")
    keys(params, GRAPH_PARAMS[family], family)
    require(all(integer(n, 2) for n in sizes), "Graph size >= 2 required")

    if family == "erdos_renyi":
        require(probability(params["p"]) and params["p"] > 0, "Invalid ER p")
    elif family == "barabasi_albert":
        require(integer(params["m"], 1) and params["m"] < min(sizes), "Invalid BA m")
    elif family == "watts_strogatz":
        require(integer(params["k"], 2) and params["k"] % 2 == 0 and params["k"] < min(sizes) and probability(params["p"]), "Invalid WS parameters")
    elif family == "stochastic_block":
        require(integer(params["blocks"], 1) and params["blocks"] <= min(sizes) and probability(params["p_in"]) and probability(params["p_out"]), "Invalid SBM parameters")


def validate_threshold(spec):
    require(isinstance(spec, dict), "Threshold specification must be a mapping")
    d = spec.get("distribution")

    if d == "constant":
        keys(spec, {"distribution", "value"}, "constant threshold")
        require(0 <= rational(spec["value"]) <= 1, "Invalid threshold")
    elif d == "binary":
        keys(spec, {"distribution", "p_one"}, "binary threshold")
        require(0 <= rational(spec["p_one"]) <= 1, "Invalid binary probability")
    elif d == "uniform_grid":
        keys(spec, {"distribution", "denominator"}, "uniform_grid")
        require(integer(spec["denominator"], 1), "Invalid denominator")
    elif d == "choices":
        keys(spec, {"distribution", "values"}, "choices")
        require(isinstance(spec["values"], list) and spec["values"] and all(0 <= rational(v) <= 1 for v in spec["values"]), "Invalid thresholds")
    else:
        raise ValueError("Unknown threshold distribution")


def validate_leaders(spec, sizes):
    keys(spec, {"strategy", "count"}, "leaders")
    require(spec["strategy"] in {"random", "highest_degree", "lowest_degree", "first"}, "Unknown leader strategy")
    require(integer(spec["count"], 1) and spec["count"] <= min(sizes), "Invalid leader count")


def validate(config):
    keys(config, {"schema", "name", "classification", "seeds", "repetitions", "timeout_seconds", "output_dir", "algorithms", "compare_optimum", "compare_exact_trace", "max_exact_candidates", "cases"}, "config")
    require(config["schema"] == 1, "Unsupported config schema")
    require(isinstance(config["name"], str) and config["name"] and all(c.isalnum() or c in "-_" for c in config["name"]), "Unsafe config name")
    require(config["classification"] in {"validation", "experiment"}, "Invalid classification")
    require(isinstance(config["output_dir"], str) and config["output_dir"], "Invalid output directory")
    require(isinstance(config["seeds"], list) and config["seeds"] and all(integer(s) for s in config["seeds"]) and len(set(config["seeds"])) == len(config["seeds"]), "Unique nonnegative seeds required")

    for key in ("repetitions", "timeout_seconds", "max_exact_candidates"):
        require(integer(config[key], 1), f"Invalid {key}")

    for key in ("compare_optimum", "compare_exact_trace"):
        require(type(config[key]) is bool, f"Invalid {key}")

    require(isinstance(config["algorithms"], list) and config["algorithms"], "Algorithms required")
    seen = set()

    for a in config["algorithms"]:
        keys(a, {"name", "arithmetic"}, "algorithm")
        require(a["name"] in ALGORITHMS and a["arithmetic"] in {"exact", "float"}, "Invalid algorithm")
        require(a["name"] in {"reference", "optimized"} or a["arithmetic"] == "exact", "Baseline/exact solver arithmetic must be exact")
        require((a["name"], a["arithmetic"]) not in seen, "Duplicate algorithm")
        seen.add((a["name"], a["arithmetic"]))

    require(isinstance(config["cases"], list) and config["cases"], "Cases required")

    for case in config["cases"]:
        require(isinstance(case, dict), "Case must be a mapping")
        kind = case.get("kind")
        if kind == "synthetic":
            keys(case, {"kind", "family", "sizes", "graph_params", "thresholds", "leaders"}, "synthetic case")
        elif kind == "reduction":
            keys(case, {"kind", "family", "sizes", "graph_params", "reduction"}, "reduction case")
            require(case["reduction"] in {"vertex_cover", "dominating_set"}, "Unknown reduction")
        elif kind == "theory":
            keys(case, {"kind", "family", "sizes"}, "theory case")
            require(case["family"] in THEORY, "Unknown theoretical family")
        elif kind == "real":
            keys(case, {"kind", "dataset_ids", "thresholds", "leaders"}, "real case")
            ids = case["dataset_ids"]
            require(isinstance(ids, list) and ids and all(isinstance(s, str) and s for s in ids), "Invalid dataset IDs")
            require("*" not in ids or ids == ["*"], "Wildcard must be alone")
            validate_threshold(case["thresholds"])
            validate_leaders(case["leaders"], [10**18])
            continue
        else:
            raise ValueError("Unknown case kind")
        sizes = case["sizes"]
        require(isinstance(sizes, list) and sizes and len(set(sizes)) == len(sizes), "Unique sizes required")
        if kind in {"synthetic", "reduction"}:
            validate_graph(case["family"], sizes, case["graph_params"])
        if kind == "synthetic":
            validate_threshold(case["thresholds"])
            validate_leaders(case["leaders"], sizes)
        if kind == "theory":
            minimum = THEORY[case["family"]]
            require(all(integer(n, minimum) and (minimum != 0 or n == 0) for n in sizes), "Invalid theory parameter")
    return config


class UniqueSafeLoader(yaml.SafeLoader):
    """Reject duplicate mapping keys instead of silently overriding values."""


def _unique_mapping(loader, node, deep=False):
    result = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if key in result:
            raise ValueError(f"Duplicate YAML key: {key}")

        result[key] = loader.construct_object(value_node, deep=deep)
    return result


UniqueSafeLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _unique_mapping)


def load_config(path):
    return validate(yaml.load(Path(path).read_text(encoding="utf-8"), Loader=UniqueSafeLoader))


def jobs(config, allow_real=False):
    validate(config)
    expanded = []
    for i, case in enumerate(config["cases"]):
        if case["kind"] == "real":
            require(allow_real, "Real-network runs require --allow-real")
            rows = manifest()
            ids = sorted(rows) if case["dataset_ids"] == ["*"] else case["dataset_ids"]
            require(ids, "No approved real networks registered")
            for dataset_id in ids:
                require(dataset_id in rows, f"Dataset not registered: {dataset_id}")
                path = ROOT / "datasets/processed" / f"{dataset_id}.json"
                require(path.is_file(), f"Preprocess dataset first: {dataset_id}")
                data = json.loads(path.read_text(encoding="utf-8"))
                require(data["source_sha256"] == rows[dataset_id]["sha256"], "Stale processed dataset")
                g = load_graph(path)
                validate_leaders(case["leaders"], [len(g)])
                expanded.append((i, case, dataset_id, str(path), sha256(path)))
        else:
            expanded.extend((i, case, n, None, None) for n in case["sizes"])

    result = []

    for (i, case, size, path, checksum), seed, rep, alg in product(expanded, config["seeds"], range(config["repetitions"]), config["algorithms"]):
        namespace = f"case{i}:{size}"
        result.append({"case_id": i, "case": case, "size": size, "dataset_path": path, "dataset_sha256": checksum,
                       "seed": seed, "repetition": rep, "effective_seed": derive_seed(seed, rep, namespace),
                       "algorithm": alg, "classification": config["classification"],
                       "compare_optimum": config["compare_optimum"], "compare_exact_trace": config["compare_exact_trace"],
                       "max_exact_candidates": config["max_exact_candidates"]})
    return result
