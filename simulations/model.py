"""Explicit local model. A sweep has four simultaneous disjoint-edge phases."""
from collections import deque
import heapq
import numpy as np


def matchings(side, alive=None):
    if side < 4 or side % 2:
        raise ValueError('An even torus side >=4 is required.')
    ids = np.arange(side * side).reshape(side, side)
    phases = []
    for axis in (1, 0):
        for parity in (0, 1):
            sl = [slice(None), slice(None)]
            sl[axis] = slice(parity, None, 2)
            u = ids[tuple(sl)].ravel()
            v = np.roll(ids, -1, axis=axis)[tuple(sl)].ravel()
            if alive is not None:
                keep = alive[u] & alive[v]
                u, v = u[keep], v[keep]
            phases.append((u, v))
    return phases


def sweep(x, phases, h=1, cap=None):
    """Modify integer queues in place; return transactions, unit-hops, probes."""
    transactions = units = probes = 0
    for u, v in phases:
        d = x[u] - x[v]  # Both endpoint states precede the simultaneous phase.
        amount = np.where(np.abs(d) > h, np.abs(d) // 2, 0)
        q = np.sign(d) * amount
        x[u] -= q
        x[v] += q
        transactions += np.count_nonzero(q)
        units += int(amount.sum())
        probes += 2 * len(u)
    if cap is not None and x.max(initial=0) > cap:
        raise AssertionError('Averaging exceeded queue capacity.')
    return int(transactions), units, probes


def fluid_sweep(x, side, alpha=.2):
    """One Jacobi round, not a four-phase sweep; divisible-load reference."""
    a = x.reshape(side, side)
    delta = alpha * (np.roll(a, 1, 0) + np.roll(a, -1, 0)
                     + np.roll(a, 1, 1) + np.roll(a, -1, 1) - 4 * a)
    x += delta.ravel()


def neighbors(side, alive=None):
    n = side * side
    if alive is None:
        alive = np.ones(n, bool)
    adj = [[] for _ in range(n)]
    for u, v in matchings(side, alive):
        for a, b in zip(u.tolist(), v.tolist()):
            adj[a].append(b)
            adj[b].append(a)
    return adj


def components(adj, alive):
    labels = np.full(len(alive), -1, int)
    groups = []
    for start in np.flatnonzero(alive):
        if labels[start] >= 0:
            continue
        labels[start] = len(groups)
        group, todo = [], [int(start)]
        while todo:
            u = todo.pop()
            group.append(u)
            for v in adj[u]:
                if labels[v] < 0:
                    labels[v] = labels[start]
                    todo.append(v)
        groups.append(np.array(group, int))
    return labels, groups


def distances(adj, source):
    d = np.full(len(adj), -1, int)
    d[source] = 0
    todo = deque([source])
    while todo:
        u = todo.popleft()
        for v in adj[u]:
            if d[v] < 0:
                d[v] = d[u] + 1
                todo.append(v)
    return d


def hotspot_weights(side):
    a = np.zeros((side, side))
    a[:side//4, :side//4] = 1
    return .2 / (side * side) + .8 * a.ravel() / a.sum()


def closed_initial(side, seed):
    rng = np.random.default_rng(np.random.SeedSequence([110, side, seed]))
    return rng.multinomial(64 * side * side, hotspot_weights(side))


def failure_mask(side, seed, p=None, cut=False):
    rng = np.random.default_rng(np.random.SeedSequence([220, side, seed]))
    alive = rng.random(side * side) >= (0 if p is None else p)
    if cut:
        a = alive.reshape(side, side)
        a[:, 0] = False
        a[:, side//2] = False
    return alive


def allocate_jsw(x, capacities, count, tie_order):
    """Central ingress: sequentially minimize predicted normalized backlog."""
    rank = np.empty(len(x), int)
    rank[tie_order] = np.arange(len(x))
    heap = [((int(x[i])+1)/int(capacities[i]), int(rank[i]), i)
            for i in range(len(x))]
    heapq.heapify(heap)
    for _ in range(int(count)):
        _, r, i = heapq.heappop(heap)
        x[i] += 1
        heapq.heappush(heap, ((int(x[i])+1)/int(capacities[i]), r, i))


def broadcast(side, alive, source):
    """Persistent bit; newly informed vertices send once on all alive edges."""
    phases = matchings(side, alive)
    informed = np.zeros(side*side, bool)
    informed[source] = True
    frontier = informed.copy()
    times = np.full(side*side, -1, int)
    times[source] = 0
    coverage, messages, t = [1], 0, 0
    while frontier.any():
        received = np.zeros_like(frontier)
        for u, v in phases:
            received[v] |= frontier[u]
            received[u] |= frontier[v]
            messages += int(frontier[u].sum() + frontier[v].sum())
        frontier = received & ~informed
        if not frontier.any():
            break
        t += 1
        informed |= frontier
        times[frontier] = t
        coverage.append(int(informed.sum()))
    return times, coverage, messages
