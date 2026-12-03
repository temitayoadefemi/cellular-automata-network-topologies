# Cellular Automata on Network Topologies

Simulation code and numerical data for **Cellular Automata on Network Topologies: Local Load Balancing, Communication Costs, and Failures**, by Temitayo Adefemi.

This repository contains the computational artifact accompanying the paper: the simulator, invariant tests, saved inputs, per-run observations, statistical summaries, figure-generation code, and a readable data workbook. The numerical results were generated in September 2026; this public release packages those existing results without rerunning or changing them.

The model studies local load balancing on square periodic lattices, threshold-dependent communication and queueing costs, node failure, and persistent-bit broadcast. Its results concern the stated simulation model, not a deployed distributed network.

## Start here

- [Data dictionary](data/README.md): file definitions, units, and uncertainty conventions.
- [Companion workbook](data/simulation-data.xlsx): replicate observations, summaries, and plotted values.
- [Executed experiment protocol](results/experiment-protocol.md): original design and declared follow-up checks.
- [Queueing observations](data/dynamic_runs.csv), [summary intervals](data/dynamic_summary.csv), and [paired policy effects](data/paired_effects.csv).
- [Model](simulations/model.py), [experiment runner](simulations/run_experiments.py), and [analysis and figures](simulations/analyze.py).
- [Versioned releases](https://github.com/temitayoadefemi/cellular-automata-network-topologies/releases): downloadable snapshots for citation and journal supplements.

## Reproduce

Use Python 3.12 and the pinned dependencies. The recorded experiments used Python 3.12.14, NumPy 2.5.3, pandas 3.0.5, and Matplotlib 3.11.1.

```sh
git clone https://github.com/temitayoadefemi/cellular-automata-network-topologies.git
cd cellular-automata-network-topologies
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python simulations/test_model.py
```

To regenerate the ten figures from the included observations:

```sh
.venv/bin/python simulations/analyze.py --figures-only
```

To rerun the complete study, followed by the statistical summaries, tables, and figures:

```sh
.venv/bin/python simulations/run_experiments.py --only all --seeds 30
.venv/bin/python simulations/analyze.py
```

Individual stages are `static`, `dynamic`, `failures`, `dissemination`, `timing`, and `sensitivity`. Rerunning a stage overwrites its generated files. The full analysis expects the complete 30-seed study. Serial timing results depend on the host; they are not distributed speedup measurements. The analysis records 10,000 percentile-bootstrap resamples using seed 1102026.

All figure and table outputs retain their original paths under `latex/figures/` and `latex/tables/`. LaTeX is not needed to run the model or generate those outputs. Figures use the bundled New Computer Modern Roman fonts, white backgrounds, and the paper's six-color palette. Third-party font notices are retained under `fonts/newcm/`.

## Included experiments

| Experiment | Configuration/seed/policy outcomes |
|---|---:|
| Static redistribution | 480 |
| Open queueing, seven policies | 1,890 |
| Node failure | 300 |
| Information dissemination | 480 |
| Phase-order sensitivity | 240 |
| **Total** | **3,390** |

Each substantive configuration uses 30 seeds. Policies share inputs within each configuration, so the 3,390 outcomes are paired measurements, not 3,390 independent datasets. The separate timing study contains 126 measurements, comprising 21 batches at six lattice sizes. The 270 saved queueing input files contain the actual arrivals, capacities, and tie permutations used across policies.

![Queueing results](latex/figures/queue_results.png)

## Reading the data

`data/dynamic_summary.csv` contains means and conditional 95% seed-bootstrap intervals for all three offered loads, including those omitted from the paper's compact table. `data/dynamic_runs.csv` retains the individual outcomes, and `data/paired_effects.csv` contains within-seed policy contrasts. The XLSX workbook is a readable export of the CSV-derived results.

`simulations/prepare_workbook.py` recreates the workbook's typed JSON intermediate. The optional original XLSX exporter, `simulations/build_workbook.mjs`, requires the Codex bundled `@oai/artifact-tool` runtime. That exporter is not required to reproduce any numerical result or figure; the completed workbook and all underlying CSV data are included.

An integer sweep comprises four disjoint pair phases; a fluid update comprises one synchronous communication round. Polling traffic and positive migration batches are counted separately. Removed-node queues are lost; subsequent balancing conserves only surviving component totals. Reported queue means cover epochs 101–400 of finite runs, not proven stationary delays. Seed intervals describe variation conditional on the chosen topology, workload, and timing assumptions; they do not measure uncertainty over those model choices.

## Verification and citation

The nine model checks cover conservation, nonnegativity, phase semantics, stabilization properties, reference calculations, and agreement of broadcast times with breadth-first search. Original execution logs and stage metadata accompany the observations. `SHA256SUMS` identifies the release files; on macOS or Linux, verify them with:

```sh
shasum -a 256 -c SHA256SUMS
```

Use the versioned release when citing the computational artifact; citation metadata are provided in `CITATION.cff`. The GitHub release URL identifies a code/data snapshot and is not an archival DOI. The author's code and data retain their existing rights; this release does not impose a new license. Third-party fonts retain their upstream licenses.
