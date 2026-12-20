"""YAML-driven, isolated and timeout-bounded experimental runner."""
import argparse
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import traceback
from dataclasses import asdict
import yaml
from tals import TALSInstance, optimized_greedy, reference_greedy, exact_solver
from tals.algorithms.random_baseline import random_baseline
from tals.algorithms.degree_baseline import degree_baseline
from tals.generators.synthetic_graphs import synthetic_graph
from tals.generators.leader_sets import leader_set
from tals.generators.thresholds import thresholds
from tals.generators import counterexamples as ce
from tals.reductions.dominating_set import dominating_set_instance
from tals.reductions.vertex_cover import vertex_cover_instance
from tals.models.equilibrium import equilibrium
from tals.models.french_degroot import harmonic_residual
from tals.validation.feasibility import verify
from tals.utils.graph_io import instance_hash, write_instance
from tals.utils.logging import write_json, json_default
from tals.utils.random_state import derive_seed
from experiments.configuration import load_config, jobs
from datasets.preprocess import load_graph
from datasets.download import sha256, ROOT
from scripts.collect_environment import collect


def build_instance(job):
    c, size, seed = job["case"], job["size"], job["effective_seed"]
    if c["kind"] == "theory":
        return {"path_example": lambda: ce.path_example(), "path_nonuniform": lambda: ce.path_example(True),
                "scaling": lambda: ce.scaling_example(size), "triangle": lambda: ce.triangle_example(size),
                "exponential_deficit": lambda: ce.exponential_deficit(size),
                "greedy_lower_bound": lambda: ce.greedy_lower_bound(size)}[c["family"]]()

    if c["kind"] == "real":
        if sha256(job["dataset_path"]) != job["dataset_sha256"]:
            raise ValueError("Processed dataset changed after preflight")
        g = load_graph(job["dataset_path"])
    else:
        g = synthetic_graph(c["family"], size, seed, **c["graph_params"])

    if c["kind"] == "reduction":
        return {"vertex_cover": vertex_cover_instance, "dominating_set": dominating_set_instance}[c["reduction"]](g)

    s0 = leader_set(g, seed=derive_seed(seed, 0, "leaders"), **c["leaders"])
    t = thresholds(set(g) - s0, seed=derive_seed(seed, 0, "thresholds"), **c["thresholds"])

    return TALSInstance(g, s0, t, c.get("family", str(size)))


def expected_theory(job):
    c, size = job["case"], job["size"]
    if c["kind"] != "theory":
        return None

    values = {"path_example": (1, 1), "path_nonuniform": (2, 3), "scaling": (2, 2),
              "triangle": (2, 2), "exponential_deficit": (2, 2), "greedy_lower_bound": (3, size + 1)}
    opt, greedy = values[c["family"]]

    return {"optimum": opt, "exact_greedy_cardinality": greedy, "origin": "theoretical_prediction"}


def peak_rss_bytes():
    try:
        import resource
        value = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return int(value if sys.platform == "darwin" else value * 1024)
    except (ImportError, AttributeError):
        return None


def execute(job, artifact_dir=None):
    start = time.perf_counter()
    instance = build_instance(job)
    build_seconds = time.perf_counter() - start
    fingerprint = instance_hash(instance)

    if artifact_dir is not None:
        write_instance(instance, Path(artifact_dir) / f"{fingerprint}.json")

    record = {**job, "n": len(instance.graph), "edges": instance.graph.number_of_edges(),
              "candidate_count": len(instance.candidates), "zero_leaders": len(instance.s0),
              "binary": instance.binary, "instance_sha256": fingerprint,
              "target": str(instance.target), "generation_seconds": build_seconds,
              "theory": expected_theory(job)}
    name, mode = job["algorithm"]["name"], job["algorithm"]["arithmetic"]
    t0 = time.perf_counter()
    solution = {"reference": lambda: reference_greedy(instance, mode),
                "optimized": lambda: optimized_greedy(instance, mode),
                "exact": lambda: exact_solver(instance, job["max_exact_candidates"]),
                "degree": lambda: degree_baseline(instance),
                "random": lambda: random_baseline(instance, job["effective_seed"])}[name]()
    algorithm_seconds = time.perf_counter() - t0
    t0 = time.perf_counter()
    cert = verify(instance, solution.selected)
    validation_seconds = time.perf_counter() - t0

    if not cert.feasible or not solution.feasible:
        raise ArithmeticError("Algorithm returned an infeasible solution")

    record.update({"status": "ok", "algorithm_seconds": algorithm_seconds, "validation_seconds": validation_seconds,
                   "cardinality": solution.cardinality, "selected": solution.selected, "feasible": cert.feasible,
                   "certificate": cert.method, "exact_greedy_choices": solution.exact_choices,
                   "optimal_certificate": solution.optimal, "fallbacks": solution.fallbacks,
                   "diagnostics": solution.diagnostics, "trace": [asdict(step) for step in solution.trace],
                   "true_deficit": "0", "arithmetic_used": solution.arithmetic})

    if solution.opinions:
        residual = harmonic_residual(instance, solution.selected, solution.opinions)
        record["reported_max_residual"] = float(max((abs(v) for v in residual.values()), default=0))
        exact_reported = {v: Fraction(x) if not isinstance(x, float) else Fraction(float(x)) for v, x in solution.opinions.items()}
        dyadic_residual = harmonic_residual(instance, solution.selected, exact_reported)
        record["reported_max_residual_exact"] = str(max((abs(v) for v in dyadic_residual.values()), default=0))
    else:
        record["reported_max_residual"] = None
    optimum = solution if solution.optimal else None

    if job["compare_optimum"] and optimum is None:
        t0 = time.perf_counter()
        optimum = exact_solver(instance, job["max_exact_candidates"])
        record["optimum_seconds"] = time.perf_counter() - t0
    record["optimum"] = optimum.cardinality if optimum is not None else None
    record["observed_ratio"] = str(Fraction(solution.cardinality, optimum.cardinality)) if optimum is not None and optimum.cardinality else None

    if job["compare_exact_trace"] and name in {"reference", "optimized"}:
        t0 = time.perf_counter()
        oracle = reference_greedy(instance, "exact")
        record["matches_exact_trace"] = solution.selected == oracle.selected
        record["exact_reference_cardinality"] = oracle.cardinality
        record["reference_validation_seconds"] = time.perf_counter() - t0
        true_x = equilibrium(instance, solution.selected, "exact")
        absolute_error = max((abs(Fraction(solution.opinions[v]) - true_x[v]) for v in instance.graph), default=Fraction(0))
        record["max_opinion_absolute_error"] = float(absolute_error)
        record["max_opinion_absolute_error_exact"] = str(absolute_error)
        if solution.exact_choices and absolute_error != 0:
            raise AssertionError("Exact equilibrium differs from direct solve")
        if solution.exact_choices and not record["matches_exact_trace"]:
            raise AssertionError("Exact greedy trace disagrees with reference")
    theory = record["theory"]

    if theory is not None:
        if optimum is not None and optimum.cardinality != theory["optimum"]:
            raise AssertionError("Exact optimum differs from theoretical prediction")

        if solution.exact_choices and solution.cardinality != theory["exact_greedy_cardinality"]:
            raise AssertionError("Exact greedy differs from theoretical prediction")

    record["total_worker_seconds"] = time.perf_counter() - start
    record["worker_peak_rss_bytes"] = peak_rss_bytes()

    return record


def worker(job_path, output_path, artifacts):
    job = json.loads(Path(job_path).read_text(encoding="utf-8"))
    try:
        record = execute(job, artifacts)
    except Exception as exc:
        record = {**job, "status": "error", "error": f"{type(exc).__name__}: {exc}",
                  "traceback": traceback.format_exc(), "worker_peak_rss_bytes": peak_rss_bytes()}
    write_json(output_path, record)


def run(config_path, *, allow_real=False, output_override=None):
    config = load_config(config_path)
    all_jobs = jobs(config, allow_real=allow_real)
    output = Path(output_override or config["output_dir"]).resolve()
    run_id = config["name"] + "-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    raw = output / "raw" / run_id
    raw.mkdir(parents=True, exist_ok=False)
    metadata = output / "metadata" / run_id
    metadata.mkdir(parents=True, exist_ok=False)
    # Record actual worker environment. Pin thread counts unless caller set them.
    env = os.environ.copy()
    for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        env.setdefault(key, "1")
    env.setdefault("PYTHONHASHSEED", "0")
    env["PYTHONPATH"] = str(ROOT / "src") + os.pathsep + str(ROOT) + os.pathsep + env.get("PYTHONPATH", "")
    environment = collect()
    environment["worker_threads"] = {key: env[key] for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "PYTHONHASHSEED")}
    write_json(metadata / "environment.json", environment)
    (metadata / "config.yaml").write_text(yaml.safe_dump(config, sort_keys=False), encoding="utf-8")
    config_hash = hashlib.sha256(yaml.safe_dump(config, sort_keys=True).encode()).hexdigest()
    failures = 0
    with (raw / "records.jsonl").open("w", encoding="utf-8") as log:
        for index, job in enumerate(all_jobs):
            t0 = time.perf_counter()
            with tempfile.TemporaryDirectory() as tmp:
                source, result = Path(tmp) / "job.json", Path(tmp) / "result.json"
                write_json(source, job)
                try:
                    proc = subprocess.run([sys.executable, "-m", "experiments.run_experiments", "--worker", str(source), str(result), str(raw / "instances")],
                                          cwd=ROOT, env=env, capture_output=True, text=True, timeout=config["timeout_seconds"])
                    if proc.returncode or not result.exists():
                        record = {**job, "status": "error", "error": f"Worker exited {proc.returncode}: {proc.stderr[-4000:]}"}
                    else:
                        record = json.loads(result.read_text(encoding="utf-8"))
                except subprocess.TimeoutExpired:
                    record = {**job, "status": "timeout", "error": f"Exceeded {config['timeout_seconds']} seconds"}
            record.update({"run_id": run_id, "job_index": index, "config_sha256": config_hash,
                           "source_sha256": environment["source_sha256"], "git_commit": environment["git_commit"],
                           "metadata_path": str(Path("metadata") / run_id / "environment.json"), "wall_seconds": time.perf_counter() - t0,
                           "timeout_seconds": config["timeout_seconds"]})
            log.write(json.dumps(record, default=json_default, allow_nan=False) + "\n")
            log.flush()
            failures += int(record["status"] != "ok")
            print(f"[{index+1}/{len(all_jobs)}] {job['algorithm']} {job['size']}: {record['status']}", flush=True)
    write_json(metadata / "summary.json", {"run_id": run_id, "jobs": len(all_jobs), "failures": failures, "classification": config["classification"]})
    print(f"Records: {raw / 'records.jsonl'}")
    return raw, failures


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("config", nargs="?")
    p.add_argument("--validate", action="store_true")
    p.add_argument("--allow-real", action="store_true")
    p.add_argument("--output-dir")
    p.add_argument("--worker", nargs=3, metavar=("JOB", "OUTPUT", "ARTIFACTS"), help=argparse.SUPPRESS)
    args = p.parse_args()

    if args.worker:
        worker(*args.worker)
    elif args.config and args.validate:
        config = load_config(args.config)
        print(f"Valid schema: {config['name']}")
    elif args.config:
        _, failures = run(args.config, allow_real=args.allow_real, output_override=args.output_dir)
        raise SystemExit(int(failures != 0))
    else:
        p.error("A YAML configuration is required")


if __name__ == "__main__":
    main()
