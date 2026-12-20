# Reproducibility

The artifact targets Linux/Python 3.13.5. `requirements.lock` pins the direct and transitive dependencies observed in the validation environment, including build tooling. 
```bash
make setup
make lint
make test
make smoke
make quick
```

Docker:

```bash
docker build -t tals:0.1.0 .
docker run --rm tals:0.1.0
docker run --rm -v "$PWD/results:/artifact/results" tals:0.1.0 bash scripts/reproduce.sh smoke
```

## Run contract

Each configuration enumerates case, size, seed, repetition and algorithm. The effective seed is derived by SHA-256 from the base seed, repetition and case/size namespace; the same instance is used across algorithms in that case. `random` baseline uses its recorded seed. Graph generators use deterministic library seeds; connected random models are conditioned on connectivity by bounded rejection, not silently connected by inserting edges. Node ordering is canonical, independent of graph insertion order.

`make`/reproduction scripts set BLAS/OpenMP threads to one and Python hash seed to zero. A directly invoked runner records inherited thread settings and supplies defaults. Each job is a fresh Python process with a timeout that includes startup, generation, solving and validation. Algorithm time excludes instance generation, the runner's additional independent validation, and separate optimum/reference comparisons. Solver-internal certification is included. Process peak RSS includes imports, instance generation and validation; it is not incremental solver allocation. Linux/macOS RSS is normalized to bytes; unsupported systems report null. Timeouts/errors have no fabricated timing/cardinality; parent wall time and reason are logged.

## Full level

Register approved data in `datasets/manifest.csv`, download and preprocess it, confirm experiment parameters, then explicitly enable real-network execution:

```bash
.venv/bin/python -m datasets.download
.venv/bin/python -m datasets.preprocess
ALLOW_REAL=1 make reproduce LEVEL=full
```

The full protocol fails before running if no approved processed real network is available. `make reproduce` without a level runs quick validation. 
