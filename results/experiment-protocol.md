# Executed experiment protocol

This record separates the initial design from follow-up checks added after inspecting the first runs. It is a local research record, not a public preregistration. All listed cases, including unfavorable outcomes, are retained.

## Initial design

- Model: even square torus with four von Neumann neighbors. Horizontal-even, horizontal-odd, vertical-even and vertical-odd matchings form four sequential phases per sweep. Pair endpoints update simultaneously within each phase.
- Integer rules: transfer floor-half of the absolute queue difference from higher to lower queue when that difference exceeds h, for h=1,4,8. The donor retains an odd extra unit. h=1 is the conventional dimension-exchange reference. Fluid Jacobi diffusion uses alpha=0.2 and one communication round per step.
- Static redistribution: L=8,16,32,64; 30 paired seeds; exactly 64N units allocated multinomially with a 0.8 hotspot mixture and a 0.2 uniform background. The hotspot occupies a square of side L/4. Record target attainment, first 99% variance reduction, stopping step, terminal CV, batches, unit-hops and probes. Integer rules stop at a full sweep without transfers; the fluid rule stops at variance ratio <=1e-8. Maximum 8192 steps. Preserve missing targets rather than substituting the horizon. Every integer run ultimately reached a certified fixed point.
- Open queues: L=16; 400 epochs with summary statistics over epochs 101-400; 30 seeds per scenario/load. Offered loads are 0.60,0.85,0.95 of aggregate capacity. Scenarios are uniform arrivals with homogeneous service, hotspot arrivals with homogeneous service, and uniform arrivals with half the nodes serving one unit and half serving three. Initial policies are source only, h=1/4/8, round robin and global shortest normalized work. Identical sampled arrivals and capacities are paired within each case. Per-node cap is 1000000 with explicit overflow accounting. An epoch admits arrivals, balances where applicable, and serves work. Statistics describe finite runs, not established stationarity.
- Failure study: L=32; h=1,4; 30 paired seeds; remove nodes after 20 sweeps. Conditions are independent probabilities 0,0.10,0.25,0.40, or deletion of columns 0 and L/2. Count removed queues as lost; continue on the fixed surviving graph to stabilization or 8192 further sweeps. Record retention, components, largest-component fraction, within/between variance and stopping time.
- Dissemination: persistent-bit neighbor OR with once-only frontier sends; L=8,16,32,64; failure probabilities 0,0.10,0.25,0.40; 30 seeds. Compare every arrival time with independent BFS. Check a local Hamiltonian token on the intact torus and a single-seed strict-majority negative control.
- Timing: serial NumPy sweeps at L=8,16,32,64,128,256. Ten warm-up sweeps precede 21 batches of 50 sweeps. Report median and interquartile range. These are measurements on one host, not independent deployment trials or distributed speedup results.
- Uncertainty: seed is the independent replicate. Mean intervals use 10000 percentile-bootstrap resamples, analysis seed 1102026. Relative policy changes are paired within seed before bootstrapping. Convergence-curve bands are replicate percentiles, not confidence intervals.

## Declared follow-ups

Capacity-weighted round robin was added to all queue cases after the initial heterogeneous-service results showed the capacity-blind baseline's overload. The same seeded cases were rerun and the actual arrival arrays, capacities and tie permutations saved. This stronger reference prevents attributing a capacity-blind policy's failure to a unique CA benefit.

A phase-order check was added at L=32 for h=1,4 and 30 seeds: standard order, reverse order, exchanged horizontal/vertical phases, and exchanged even/odd phase order in both directions. No threshold tuning or broad optimization was performed.

## Random inputs and records

Seeds are 0 through 29. Static inputs use NumPy SeedSequence([110,L,seed]); failure masks use [220,L,seed]. Queue inputs use [330,scenario_index,rate_index,seed]. Broadcast source selection uses [440,L,seed], and the timing initializer uses seed 550. The executable definitions in `simulations/model.py` and `simulations/run_experiments.py` specify ordering and sampling exactly. The 270 saved queue input files remove ambiguity about those paired inputs.

The final study contains 480 static, 1890 queue, 300 failure, 480 dissemination and 240 phase-order outcomes: 3390 paired configuration/seed/policy outcomes, plus 126 timing batches. Metadata files retain execution commands, versions, horizons and durations. Run logs record actual completed execution. The manuscript reports the resulting tradeoffs and limitations rather than treating the protocol as evidence of universal superiority.
