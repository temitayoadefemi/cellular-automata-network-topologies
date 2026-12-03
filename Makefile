PYTHON ?= python3
.PHONY: test figures analysis simulate verify
test:
	$(PYTHON) simulations/test_model.py
figures:
	$(PYTHON) simulations/analyze.py --figures-only
analysis:
	$(PYTHON) simulations/analyze.py
simulate:
	$(PYTHON) simulations/run_experiments.py --only all --seeds 30
verify:
	shasum -a 256 -c SHA256SUMS
