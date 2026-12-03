# Data dictionary

All scientific observations in this folder were produced by the included simulation code. They are synthetic model results, not measured network traces. A row in a `*_runs.csv` file is a configuration/seed/policy outcome. Most policy comparisons reuse the same seed-level inputs.

| File | Contents and units |
|---|---|
| `static_runs.csv` | Side length, policy, seed, first 99% variance-reduction step, target flag, stopping step, initial/final variance (work units squared), terminal CV (dimensionless), max edge discrepancy (work units), migration batches, unit-hops and probes. Fluid costs are blank, not zero. |
| `static_curves.csv` | L=16 trajectories: per-seed variance ratio and CV at recorded sweeps/rounds. |
| `static_snapshots.npz` | Selected L=16 seed-0 queue arrays: initial, intermediate and final. Figure color scales are explicitly shown. |
| `dynamic_runs.csv` | 30 paired seeds for each scenario, offered load and policy. Queue and variance are time averages after service over epochs 101-400. Utilization divides service by available capacity. Communication columns are per epoch. Final queue, arrivals, services and drops cover the whole 400 epochs. |
| `dynamic_traces.csv` | Full epoch-level mean queue and completed work for the first five seeds at offered load 0.85. Included for inspection; not an extra set of replicates. |
| `inputs/*.npz` | Actual queueing arrival arrays with shape (400,256), capacities and tie-order permutation, 270 configurations/seeds. All policies in a case use exactly the same saved input. |
| `failure_runs.csv` | Work retention and lost units after node removal at L=32, component count, largest-component fraction, survivor CV, within/between variance and post-failure stopping step. |
| `failure_snapshots.npz` | Seed-0 arrays before and after continued balancing; NaN marks failed nodes. |
| `dissemination_runs.csv` | Surviving source, reachable nodes, coverage fraction, completion round, lifetime message count and BFS verification. No-failure token time is N-1. |
| `dissemination_curves.csv` | Seed-0 L=32 informed-set growth. |
| `phase_sensitivity.csv` | Declared follow-up: four phase orders at L=32 and h=1/4, 30 seeds. |
| `runtime_runs.csv` | Serial elapsed milliseconds per sweep, averaged over 50 sweeps in each of 21 batches per lattice size. |
| `*_summary.csv` | Grouped means and 95% percentile-bootstrap intervals over 30 seeds. Static t99 means/intervals are conditional on success and n gives the successful count. |
| `paired_effects.csv` | Seed-paired h4 versus h1 effects: percent reduction in batches/messages, or added mean queue per node, with bootstrap intervals. |
| `plot_static_convergence.csv` | Plot-ready mean trajectories and replicate quantile bands on a common communication-subround clock; terminal states are carried forward for display. |
| `plot_runtime.csv` | Median and interquartile batch timings. |
| `metadata_*.json` | Stage command, versions, platform, seeds, horizons, capacity and execution duration. |
| `simulation-data.xlsx` | Readable companion with replicate outcomes and grouped/plot-ready values. |

## Key definitions

- One integer step/sweep = four disjoint pair phases. One fluid step = one synchronous Jacobi round.
- Static means are exactly 64 units per node. Initial hotspot mixture is 0.8 over a square occupying 1/16 of nodes plus a 0.2 uniform background.
- CV = population standard deviation across active queues / active mean. Variances divide by the node count, not node count minus one.
- Threshold h triggers only when the absolute difference exceeds h, with floor-half transferred and an odd residual left at the donor.
- An empty t99 with `t99_censored=True` means nonattainment. For the integer runs this is certified terminal nonattainment because every run stabilized before the horizon.
- A stopping step includes the final empty sweep needed to certify no transfers. Fluid stopping instead uses variance ratio <=1e-8.
- Each active edge contributes two queue advertisements per sweep. Each nonzero transfer contributes one migration batch. Payload volume is tracked by unit-hops. No threshold saves polling in this implementation.
- `queue_growth` = (mean queue in the final 50 measured epochs minus mean queue in the first 50 measured epochs) / 250. It is a descriptive trend, not a stability estimator.
- Failure retention denominator is work immediately before the failure event; failed queues are removed. The largest component and dissemination coverage denominators are surviving nodes.
- Broadcast lifetime messages include the final frontier's transmissions even after every reachable node has received the bit. No message crosses a failed node.
- Global JSW uses all queues, fixed capacities and sequential updates inside each arrival batch. Weighted RR repeats each node c_v times in a static ingress cycle. The broader ingress access is not counted as local lattice routing.

## Uncertainty

The analysis bootstraps 30 seed-level outcomes with 10,000 resamples and RNG seed 1102026. Relative effects are paired seed-wise before averaging. Static-curve bands are 2.5th and 97.5th percentiles of outcomes, not confidence bands. Timings use median and interquartile range. Zero or very small intervals can reflect the tightly controlled initial-load generator; they do not imply certainty over other workload families.
