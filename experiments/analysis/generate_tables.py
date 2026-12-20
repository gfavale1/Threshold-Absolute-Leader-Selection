"""Emit standalone LaTeX tabular fragments with escaped labels."""
import argparse
import csv
from pathlib import Path


def escape(value):
    mapping = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#",
               "_": r"\_", "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}
    return "".join(mapping.get(c, c) for c in str(value))


def number(value):
    return f"{float(value):.5g}" if value else "--"


def tables(root="results"):
    root = Path(root)
    dest = root / "tables"
    dest.mkdir(parents=True, exist_ok=True)
    output = []

    for path in sorted((root / "aggregated").glob("*.csv")):
        with path.open(newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))

        if not rows:
            continue

        lines = [f"% {rows[0]['classification']} data; means over successful jobs only.",
                 r"\begin{tabular}{llrrrrr}", r"\hline",
                 r"Case & Algorithm & $n$ & OK/All & $K$ & Time (s) & Ratio \\", r"\hline"]

        for r in rows:
            n = r["n_min"] if r["n_min"] == r["n_max"] else f"{r['n_min']}--{r['n_max']}"
            cells = [escape(f"{r['case_id']}: {r['family']}"), escape(f"{r['algorithm']}/{r['arithmetic']}"),
                     n or "--", f"{r['successes']}/{r['attempts']}", number(r["cardinality_mean"]),
                     number(r["algorithm_seconds_mean"]), number(r["observed_ratio_mean"])]
            lines.append(" & ".join(cells) + r" \\")

        lines += [r"\hline", r"\end{tabular}", ""]
        target = dest / f"{path.stem}.tex"
        target.write_text("\n".join(lines), encoding="utf-8")
        output.append(target)

    if not output:
        raise ValueError("No aggregated results")

    return output


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", default="results")
    args = p.parse_args()

    for path in tables(args.root):
        print(path)
