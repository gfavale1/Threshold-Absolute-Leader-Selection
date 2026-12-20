"""Aggregate each run independently; never silently pool unlike configurations."""
import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
from .statistics import summarize

METRICS = ("cardinality", "algorithm_seconds", "validation_seconds", "wall_seconds", "worker_peak_rss_bytes",
           "observed_ratio", "max_opinion_absolute_error", "reported_max_residual", "fallbacks")


def aggregate(records):
    groups = defaultdict(list)

    for r in records:
        key = (r["run_id"], r["classification"], r["case_id"], str(r["size"]),
               r["algorithm"]["name"], r["algorithm"]["arithmetic"], r["source_sha256"], r["config_sha256"])
        groups[key].append(r)

    output = []

    for key, rows in sorted(groups.items()):
        ok = [r for r in rows if r["status"] == "ok"]
        run, cls, case, size, algorithm, arithmetic, src, conf = key
        out = {"run_id": run, "classification": cls, "case_id": case, "size_parameter": size,
               "family": rows[0]["case"].get("family", "real_network"), "case_json": json.dumps(rows[0]["case"], sort_keys=True),
               "algorithm": algorithm, "arithmetic": arithmetic, "source_sha256": src, "config_sha256": conf,
               "attempts": len(rows), "successes": len(ok), "errors": sum(r["status"] == "error" for r in rows),
               "timeouts": sum(r["status"] == "timeout" for r in rows),
               "certified_feasible": sum(r.get("feasible") is True for r in ok),
               "trace_comparisons": sum(r.get("matches_exact_trace") is not None for r in ok),
               "exact_trace_matches": sum(r.get("matches_exact_trace") is True for r in ok),
               "n_min": min((r["n"] for r in ok), default=None), "n_max": max((r["n"] for r in ok), default=None)}

        for metric in METRICS:
            out.update({f"{metric}_{name}": value for name, value in summarize(r.get(metric) for r in ok).items()})

        output.append(out)

    return output


def aggregate_root(root="results"):
    root = Path(root)
    output = root / "aggregated"
    output.mkdir(parents=True, exist_ok=True)
    paths = []

    for source in sorted((root / "raw").glob("*/records.jsonl")):
        records = [json.loads(line) for line in source.read_text(encoding="utf-8").splitlines() if line.strip()]
        if not records:
            continue
        rows = aggregate(records)
        path = output / f"{source.parent.name}.csv"
        with path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        paths.append(path)

    if not paths:
        raise ValueError("No raw run records to aggregate")

    return paths


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", default="results")
    args = p.parse_args()

    for path in aggregate_root(args.root):
        print(path)
