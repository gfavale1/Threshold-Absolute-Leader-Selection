# Generated results

These directories are populated only by the runner/analysis tools. `raw/<run_id>/records.jsonl` is the primary observed record, with `instances/` containing hashed complete inputs. `metadata/<run_id>/` holds the YAML, actual environment and run summary. `aggregated/` contains descriptive CSV grouped by run, case, size and algorithm; `figures/` vector PDF plots; `tables/` LaTeX fragments. Records explicitly classify validation vs experiment and keep theoretical predictions distinct from measured ratios.

The versioned `validation/` directory at the repository root preserves the local smoke/quick/test evidence separately, so a clean future run does not mix with shipped evidence. `make clean` deletes generated outputs but preserves datasets and versioned validation evidence. Copy any future important run before cleaning. No full TASK 6 experimental data are included.
