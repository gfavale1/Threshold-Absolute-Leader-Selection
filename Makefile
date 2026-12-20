PYTHON ?= $(if $(wildcard .venv/bin/python),.venv/bin/python,python3)
LEVEL ?= quick
export PYTHONPATH := $(CURDIR)/src:$(CURDIR):$(PYTHONPATH)
export PYTHONHASHSEED := 0
export OPENBLAS_NUM_THREADS := 1
export OMP_NUM_THREADS := 1
export MKL_NUM_THREADS := 1
export MPLBACKEND := Agg
.PHONY: setup test lint smoke quick reproduce figures tables clean
setup:
	bash scripts/setup.sh
test:
	$(PYTHON) -m pytest -q
lint:
	$(PYTHON) scripts/lint.py
	$(PYTHON) -c 'from pathlib import Path; from experiments.configuration import load_config; [load_config(p) for p in Path("experiments/configs").glob("*.yaml")]'
smoke:
	PYTHON=$(PYTHON) bash scripts/reproduce.sh smoke
quick:
	PYTHON=$(PYTHON) bash scripts/reproduce.sh quick
reproduce:
	PYTHON=$(PYTHON) bash scripts/reproduce.sh $(LEVEL)
figures:
	$(PYTHON) -m experiments.analysis.aggregate
	$(PYTHON) -m experiments.analysis.generate_figures
tables:
	$(PYTHON) -m experiments.analysis.aggregate
	$(PYTHON) -m experiments.analysis.generate_tables
clean:
	$(PYTHON) scripts/clean.py
