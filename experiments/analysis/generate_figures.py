"""Vector PDF figures, by homogeneous case; no theoretical values as observations."""
import argparse
import csv
import json
from pathlib import Path
from collections import defaultdict
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def xlabel(case):
    if case["kind"] == "reduction":
        return "Original graph vertices ($n_H$)"

    if case["kind"] == "real":
        return "Dataset"

    if case["kind"] == "theory":
        return {"triangle": "Precision exponent (p)", "scaling": "Precision exponent (p)",
                "exponential_deficit": "Path vertices (m)", "greedy_lower_bound": "Number of paths (k)"}.get(case["family"], "Fixed example")

    return "Graph vertices (n)"


def figures(root="results"):
    root = Path(root)
    destination = root / "figures"
    destination.mkdir(parents=True, exist_ok=True)
    generated = []

    for path in sorted((root / "aggregated").glob("*.csv")):
        with path.open(newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        cases = defaultdict(list)

        for row in rows:
            cases[row["case_id"]].append(row)

        for cid, case_rows in sorted(cases.items()):
            case = json.loads(case_rows[0]["case_json"])
            metrics = [("algorithm_seconds", "Algorithm time (s)"), ("cardinality", "Selected leaders"),
                       ("observed_ratio", "Observed ratio to exact optimum")]

            if path.stem.startswith(("numerical_accuracy", "counterexamples")):
                metrics += [("max_opinion_absolute_error", "Maximum absolute opinion error"), ("fallbacks", "Exact fallback count")]

            for metric, ylabel in metrics:
                groups = defaultdict(list)

                for row in case_rows:
                    val = row[f"{metric}_mean"]
                    if val:
                        size = row["size_parameter"] if case["kind"] == "real" else int(row["size_parameter"])
                        groups[(row["algorithm"], row["arithmetic"])].append((size, float(val)))
                if not groups:
                    continue
                fig, ax = plt.subplots(figsize=(6.3, 4.1))

                for (algorithm, arithmetic), pairs in sorted(groups.items()):
                    points = sorted(pairs)
                    ax.plot([p[0] for p in points], [p[1] for p in points], marker="o", markersize=4,
                            label=f"{algorithm}/{arithmetic}")
                ax.set_xlabel(xlabel(case))
                ax.set_ylabel(ylabel + " (mean)")
                ax.set_title(f"{case_rows[0]['classification'].capitalize()}: {case_rows[0]['family'].replace('_',' ')}")
                ax.grid(alpha=0.25)
                ax.legend(fontsize=8)
                fig.tight_layout()
                target = destination / f"{path.stem}-case{cid}-{metric}.pdf"
                fig.savefig(target, bbox_inches="tight")
                plt.close(fig)
                generated.append(target)

    if not generated:
        raise ValueError("No plottable observed metrics; aggregate successful runs first")

    return generated


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", default="results")
    args = p.parse_args()

    for path in figures(args.root):
        print(path)
