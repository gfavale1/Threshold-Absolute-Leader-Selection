set -euo pipefail
cd "$(dirname "$0")/.."
PYTHON="${PYTHON:-python3}"
export PYTHONPATH="$PWD/src:$PWD${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONHASHSEED=0 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 MPLBACKEND=Agg
level="${1:-quick}"
case "$level" in
 smoke) configs=(smoke);;
 quick) configs=(smoke quick);;
 full) configs=(smoke correctness optimality reductions scalability thresholds leader_sensitivity structural_sensitivity counterexamples numerical_accuracy real_networks);;
 *) echo "Expected smoke, quick or full" >&2; exit 2;;
esac
if [[ "$level" == full ]]; then
  if [[ "${ALLOW_REAL:-0}" != 1 ]]; then
    echo "Full is reserved for TASK 6; approve datasets and set ALLOW_REAL=1 explicitly." >&2
    exit 2
  fi
  "$PYTHON" -c 'from experiments.configuration import load_config,jobs; jobs(load_config("experiments/configs/real_networks.yaml"),allow_real=True)'
fi
for config in "${configs[@]}"; do
  extra=()
  [[ "$config" != real_networks ]] || extra+=(--allow-real)
  "$PYTHON" -m experiments.run_experiments "experiments/configs/$config.yaml" "${extra[@]}"
done
"$PYTHON" -m experiments.analysis.aggregate
"$PYTHON" -m experiments.analysis.generate_figures
"$PYTHON" -m experiments.analysis.generate_tables
