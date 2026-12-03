"""Reproduce all observations. No fitted or fabricated observations are used."""
import argparse
import csv
import json
import platform
import sys
import time
from pathlib import Path
import numpy as np
from model import (matchings, sweep, fluid_sweep, neighbors, components, distances,
                   hotspot_weights, closed_initial, failure_mask, allocate_jsw, broadcast)

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'
POLICIES = ['source', 'h1', 'h4', 'h8', 'rr', 'wrr', 'jsw']
SCENARIOS = ['uniform', 'hotspot', 'heterogeneous']
CAP = 1_000_000


def save(name, rows):
    if not rows:
        return
    DATA.mkdir(exist_ok=True)
    with (DATA / name).open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(rows)


def static(seeds):
    records, curves, snapshots = [], [], {}
    limit = 8192
    for side in (8, 16, 32, 64):
        phases = matchings(side)
        for seed in range(seeds):
            initial = closed_initial(side, seed)
            var0 = np.var(initial)
            for policy in ('h1', 'h4', 'h8', 'fluid'):
                x = initial.astype(float) if policy == 'fluid' else initial.copy()
                t99 = None
                total_tx = total_units = total_probes = 0
                stopped = False
                h = int(policy[1:]) if policy != 'fluid' else None
                if side == 16:
                    curves.append(dict(seed=seed, policy=policy, step=0, variance_ratio=1., cv=np.std(x)/np.mean(x)))
                if side == 16 and seed == 0 and policy in ('h1', 'h4'):
                    snapshots[policy+'_0'] = x.reshape(side, side).copy()
                for t in range(1, limit+1):
                    if h is None:
                        fluid_sweep(x, side)
                        # Float reference costs recorded as unavailable, not zero.
                        tx = 1
                    else:
                        tx, units, probes = sweep(x, phases, h)
                        total_tx += tx; total_units += units; total_probes += probes
                    vr = np.var(x) / var0
                    if t99 is None and vr <= .01:
                        t99 = t
                    if side == 16 and t <= 512:
                        curves.append(dict(seed=seed, policy=policy, step=t, variance_ratio=vr, cv=np.std(x)/np.mean(x)))
                    if side == 16 and seed == 0 and policy in ('h1', 'h4') and t in (4, 16):
                        snapshots[f'{policy}_{t}'] = x.reshape(side, side).copy()
                    if (h is not None and tx == 0) or (h is None and vr <= 1e-8):
                        stopped = True
                        break
                if side == 16 and seed == 0 and policy in ('h1', 'h4'):
                    snapshots[policy+'_final'] = x.reshape(side, side).copy()
                discrepancy = max(float(np.abs(x[u]-x[v]).max(initial=0)) for u,v in phases)
                if h is not None and stopped:
                    assert discrepancy <= h
                if h is None:
                    assert np.isclose(x.sum(), initial.sum(), rtol=1e-12)
                else:
                    assert x.sum() == initial.sum()
                records.append(dict(side=side, nodes=side*side, seed=seed, policy=policy,
                    t99='' if t99 is None else t99, t99_censored=t99 is None,
                    final_step=t, stopped=stopped, initial_variance=var0,
                    final_variance=float(np.var(x)), final_cv=float(np.std(x)/np.mean(x)),
                    final_variance_ratio=float(np.var(x)/var0), edge_discrepancy=discrepancy,
                    migration_transactions='' if h is None else total_tx,
                    unit_hops='' if h is None else total_units,
                    probes='' if h is None else total_probes,
                    subrounds_per_step=1 if h is None else 4))
        print(f'static: L={side}, {seeds} seeds complete', flush=True)
    save('static_runs.csv', records); save('static_curves.csv', curves)
    np.savez_compressed(DATA / 'static_snapshots.npz', **snapshots)


def dynamic(seeds):
    side, horizon, burn = 16, 400, 100
    n = side*side
    phases = matchings(side)
    records, traces = [], []
    for si, scenario in enumerate(SCENARIOS):
        for rate_index, rate in enumerate((.60, .85, .95)):
            for seed in range(seeds):
                rng = np.random.default_rng(np.random.SeedSequence([330, si, rate_index, seed]))
                capacities = np.ones(n, dtype=np.int64)
                if scenario == 'heterogeneous':
                    capacities[rng.permutation(n)[:n//2]] = 3
                weights = hotspot_weights(side) if scenario == 'hotspot' else np.full(n, 1/n)
                arrivals = rng.poisson(rate * capacities.sum() * weights, size=(horizon, n))
                tie_order = rng.permutation(n)
                input_dir = DATA / 'inputs'
                input_dir.mkdir(exist_ok=True)
                np.savez_compressed(input_dir/f'{scenario}_{rate:.2f}_{seed:02d}.npz',
                                    arrivals=arrivals,capacities=capacities,tie_order=tie_order)
                weighted_cycle = np.repeat(np.arange(n), capacities)
                for policy in POLICIES:
                    x = np.zeros(n, dtype=np.int64)
                    pointer = 0
                    all_arrivals = all_services = all_drops = 0
                    qs, vs, services, arrivals_win = [], [], [], []
                    txs, units_win, probes_win, drops_win = [], [], [], []
                    max_seen = 0
                    for t in range(horizon):
                        a = arrivals[t]
                        total = int(a.sum())
                        if policy == 'rr':
                            quotient, remainder = divmod(total, n)
                            x += quotient
                            if remainder:
                                x[(pointer+np.arange(remainder)) % n] += 1
                            pointer = (pointer+total) % n
                        elif policy == 'wrr':
                            cycle_length = len(weighted_cycle)
                            quotient, remainder = divmod(total, cycle_length)
                            x += quotient * capacities
                            if remainder:
                                dest = weighted_cycle[(pointer+np.arange(remainder)) % cycle_length]
                                x += np.bincount(dest, minlength=n)
                            pointer = (pointer+total) % cycle_length
                        elif policy == 'jsw':
                            allocate_jsw(x, capacities, total, tie_order)
                        else:
                            x += a
                        dropped = int(np.maximum(x-CAP, 0).sum())
                        np.minimum(x, CAP, out=x)
                        if policy.startswith('h'):
                            tx, units, probes = sweep(x, phases, int(policy[1:]), CAP)
                        else:
                            tx = units = 0
                            probes = 2*n if policy == 'jsw' else 0
                        max_seen = max(max_seen, int(x.max()))
                        served = np.minimum(x, capacities)
                        x -= served
                        all_arrivals += total; all_services += int(served.sum()); all_drops += dropped
                        if t >= burn:
                            qs.append(float(x.mean())); vs.append(float(np.var(x)))
                            services.append(int(served.sum())); arrivals_win.append(total)
                            txs.append(tx); units_win.append(units); probes_win.append(probes); drops_win.append(dropped)
                        if seed < 5 and rate == .85:
                            traces.append(dict(scenario=scenario, seed=seed, policy=policy,
                                epoch=t+1, mean_queue=float(x.mean()), served=int(served.sum())))
                    assert int(x.sum()) + all_services + all_drops == all_arrivals
                    records.append(dict(scenario=scenario, rate=rate, seed=seed, policy=policy,
                        side=side, nodes=n, horizon=horizon, burn=burn, capacity=int(capacities.sum()),
                        mean_queue=float(np.mean(qs)), mean_variance=float(np.mean(vs)),
                        utilization=float(np.mean(services)/capacities.sum()),
                        mean_arrivals=float(np.mean(arrivals_win)),
                        mean_migration_transactions=float(np.mean(txs)),
                        mean_unit_hops=float(np.mean(units_win)), mean_probes=float(np.mean(probes_win)),
                        mean_messages=float(np.mean(probes_win)+np.mean(txs)),
                        final_queue=int(x.sum()), total_arrivals=all_arrivals, total_services=all_services,
                        total_drops=all_drops, max_queue_seen=max_seen,
                        queue_growth=float(np.mean(qs[-50:])-np.mean(qs[:50]))/250))
            save('dynamic_runs.csv', records); save('dynamic_traces.csv', traces)
            print(f'dynamic: {scenario}, rate={rate}, {seeds} paired seeds complete', flush=True)


def failures(seeds):
    side, horizon = 32, 8192
    records, snapshots = [], {}
    for condition, p, cut in [('p0',0,False), ('p10',.1,False), ('p25',.25,False),
                              ('p40',.4,False), ('cut',0,True)]:
        for seed in range(seeds):
            alive = failure_mask(side, seed, p, cut)
            adj = neighbors(side, alive)
            _, groups = components(adj, alive)
            phases = matchings(side, alive)
            for h in (1,4):
                x = closed_initial(side, seed)
                for _ in range(20):
                    sweep(x, matchings(side), h)
                original_mass = int(x.sum())
                lost = int(x[~alive].sum())
                x[~alive] = 0
                component_sums = [int(x[g].sum()) for g in groups]
                cv_before = float(np.std(x[alive])/np.mean(x[alive]))
                before = x.copy()
                for t in range(1, horizon+1):
                    tx, _, _ = sweep(x, phases, h)
                    if tx == 0:
                        break
                assert int(x.sum()) + lost == original_mass
                assert [int(x[g].sum()) for g in groups] == component_sums
                within = sum(float(((x[g]-x[g].mean())**2).sum()) for g in groups)/alive.sum()
                between = float(np.var(x[alive])) - within
                discrepancy = max((int(np.abs(x[u]-x[v]).max(initial=0)) for u,v in phases), default=0)
                if tx==0:
                    assert discrepancy <= h
                records.append(dict(condition=condition, nominal_p=p, seed=seed, h=h,
                    nodes=side*side, surviving=int(alive.sum()), failed_fraction=float(1-alive.mean()),
                    retained_mass=float(1-lost/original_mass), lost_work=lost,
                    components=len(groups), largest_component_fraction=max(map(len,groups))/alive.sum(),
                    initial_cv=cv_before, final_cv=float(np.std(x[alive])/np.mean(x[alive])),
                    final_variance=float(np.var(x[alive])), within_variance=within, between_variance=between,
                    stable_step=t, stopped=tx==0, edge_discrepancy=discrepancy))
                if seed==0 and h==1:
                    snapshots[condition+'_before'] = np.where(alive, before, np.nan).reshape(side, side)
                    snapshots[condition+'_after'] = np.where(alive, x, np.nan).reshape(side, side)
        print(f'failures: {condition}, {seeds} paired seeds complete', flush=True)
    save('failure_runs.csv', records)
    np.savez_compressed(DATA/'failure_snapshots.npz', **snapshots)


def dissemination(seeds):
    records, curves = [], []
    for side in (8,16,32,64):
        for p in (0,.1,.25,.4):
            for seed in range(seeds):
                alive = failure_mask(side, seed, p)
                rng = np.random.default_rng(np.random.SeedSequence([440,side,seed]))
                source = int(rng.choice(np.flatnonzero(alive)))
                adj = neighbors(side, alive)
                d = distances(adj, source)
                times, coverage, messages = broadcast(side, alive, source)
                np.testing.assert_array_equal(d, times)
                reachable = int((d>=0).sum())
                records.append(dict(side=side, nodes=side*side, p=p, seed=seed, source=source,
                    alive=int(alive.sum()), reachable=reachable, coverage=reachable/int(alive.sum()),
                    completion_round=int(d.max()), messages=messages,
                    bfs_verified=True, no_failure_token_rounds=side*side-1 if p==0 else ''))
                if seed==0 and side==32:
                    for t, count in enumerate(coverage):
                        curves.append(dict(side=side,p=p,round=t,count=count,coverage=count/int(alive.sum())))
        print(f'dissemination: L={side} complete', flush=True)
    save('dissemination_runs.csv', records); save('dissemination_curves.csv',curves)


def timing():
    records = []
    for side in (8,16,32,64,128,256):
        phases = matchings(side)
        rng = np.random.default_rng(550)
        x = rng.integers(0,100000,side*side)
        for _ in range(10):
            sweep(x, phases, 1)
        for rep in range(21):
            start = time.perf_counter_ns()
            for _ in range(50):
                sweep(x, phases, 1)
            elapsed = (time.perf_counter_ns()-start)/50/1e6
            records.append(dict(side=side,nodes=side*side,repeat=rep,milliseconds_per_sweep=elapsed,
                                sweeps_in_batch=50,implementation='serial NumPy'))
    save('runtime_runs.csv',records)


def sensitivity(seeds):
    rows = []
    side = 32
    for name, order in [('standard',[0,1,2,3]),('reverse',[3,2,1,0]),
                         ('axis_swap',[2,3,0,1]),('parity_swap',[1,0,3,2])]:
        base = matchings(side)
        phases = [base[i] for i in order]
        for seed in range(seeds):
            for h in (1,4):
                x = closed_initial(side,seed)
                for t in range(1,8193):
                    tx,_,_ = sweep(x,phases,h)
                    if tx == 0:
                        break
                rows.append(dict(order=name,seed=seed,h=h,side=side,
                    final_cv=float(np.std(x)/np.mean(x)),stable_step=t,stopped=tx==0))
    save('phase_sensitivity.csv',rows)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--seeds', type=int, default=30)
    parser.add_argument('--only', choices=['static','dynamic','failures','dissemination','timing','sensitivity','all'], default='all')
    args = parser.parse_args()
    DATA.mkdir(exist_ok=True)
    started = time.time()
    functions = dict(static=static,dynamic=dynamic,failures=failures,dissemination=dissemination,timing=timing,sensitivity=sensitivity)
    for name, fn in functions.items():
        if args.only in ('all', name):
            fn() if name=='timing' else fn(args.seeds)
    metadata = dict(seed_count=args.seeds,experiment=args.only,python=sys.version,numpy=np.__version__,
                    platform=platform.platform(),processor=platform.processor(),elapsed_seconds=time.time()-started,
                    command=sys.argv,queue_cap=CAP,static_horizon=8192,dynamic_horizon=400,burn_in=100)
    (DATA/f'metadata_{args.only}.json').write_text(json.dumps(metadata,indent=2)+'\n')
    print(json.dumps(metadata,indent=2),flush=True)


if __name__=='__main__':
    main()
