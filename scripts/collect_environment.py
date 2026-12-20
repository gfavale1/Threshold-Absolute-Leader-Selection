"""Collect actual environment and source fingerprints; no assumed hardware."""
import hashlib
import importlib.metadata
import os
import platform
from pathlib import Path
import subprocess
import sys
import io
from contextlib import redirect_stdout
import numpy as np
import scipy
from tals.utils.logging import write_json

ROOT = Path(__file__).resolve().parents[1]


def source_digest():
    files = [ROOT / f for f in ("pyproject.toml", "requirements.lock")]
    for folder in ("src", "experiments", "datasets", "scripts", "tests"):
        files += [p for p in (ROOT / folder).rglob("*") if p.is_file() and p.suffix in {".py", ".yaml"} and not any(part in {"raw", "processed"} for part in p.parts)]

    h = hashlib.sha256()

    for p in sorted(files):
        h.update(str(p.relative_to(ROOT)).encode() + b"\0" + p.read_bytes() + b"\0")

    return h.hexdigest()


def collect():
    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, stderr=subprocess.DEVNULL, text=True).strip()
        dirty = bool(subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT, text=True).strip())
    except (OSError, subprocess.SubprocessError):
        commit, dirty = None, None

    output = io.StringIO()

    with redirect_stdout(output):
        np.show_config()
        scipy.show_config()

    cpu = platform.processor() or None
    mem = None

    if Path("/proc/cpuinfo").exists():
        cpu = next((line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines() if line.startswith("model name")), cpu)

    if Path("/proc/meminfo").exists():
        mem = next((line.split(":", 1)[1].strip() for line in Path("/proc/meminfo").read_text().splitlines() if line.startswith("MemTotal:")), None)

    return {"python": sys.version, "platform": platform.platform(), "machine": platform.machine(),
            "cpu": cpu, "logical_cpus": os.cpu_count(), "host_memory": mem,
            "git_commit": commit, "git_dirty": dirty, "source_sha256": source_digest(),
            "packages": {p: importlib.metadata.version(p) for p in ("numpy", "scipy", "sympy", "networkx", "pytest", "PyYAML", "matplotlib")},
            "threads": {k: os.environ.get(k) for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "PYTHONHASHSEED")},
            "blas_build": output.getvalue()}


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", default="results/metadata/environment.json")
    args = p.parse_args()
    write_json(args.output, collect())
