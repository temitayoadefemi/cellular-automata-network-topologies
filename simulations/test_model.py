"""Independent checks for conservation, phase semantics, and claimed identities."""
import unittest
import numpy as np
from model import (matchings, sweep, fluid_sweep, neighbors, components,
                   distances, broadcast, failure_mask, allocate_jsw)


class ModelChecks(unittest.TestCase):
    def test_partition_covers_exactly_torus(self):
        for side in (4, 8, 16):
            edges = []
            for u, v in matchings(side):
                self.assertEqual(len(set(u) | set(v)), side*side)
                self.assertFalse(set(u) & set(v))
                edges.extend(tuple(sorted(e)) for e in zip(u, v))
            self.assertEqual(len(set(edges)), 2*side*side)
            deg = np.bincount(np.array(edges).ravel(), minlength=side*side)
            np.testing.assert_array_equal(deg, 4)

    def test_vectorized_matches_scalar_reference(self):
        rng = np.random.default_rng(12)
        for h in (1, 4, 8):
            x = rng.integers(0, 100, 64)
            y = x.copy()
            for u, v in matchings(8):
                before = y.copy()
                for a, b in zip(u, v):
                    d = int(before[a] - before[b])
                    q = (1 if d > 0 else -1) * (abs(d)//2) if abs(d)>h else 0
                    y[a], y[b] = before[a]-q, before[b]+q
            sweep(x, matchings(8), h)
            np.testing.assert_array_equal(x, y)

    def test_invariants_and_terminal_edges(self):
        rng = np.random.default_rng(3)
        for h in (1, 4, 8):
            alive = failure_mask(8, h, .3)
            phases = matchings(8, alive)
            adj = neighbors(8, alive)
            _, groups = components(adj, alive)
            x = rng.integers(0, 500, 64) * alive
            masses = [int(x[g].sum()) for g in groups]
            max0 = x.max()
            for _ in range(4000):
                e = int(x @ x)
                n, _, _ = sweep(x, phases, h)
                self.assertLessEqual(int(x @ x), e)
                self.assertGreaterEqual(x.min(), 0)
                self.assertLessEqual(x.max(), max0)
                self.assertEqual([int(x[g].sum()) for g in groups], masses)
                if not n:
                    break
            else:
                self.fail('Small case did not stabilize.')
            for u, v in phases:
                self.assertTrue(np.all(np.abs(x[u]-x[v]) <= h))

    def test_fixed_point_need_not_be_consensus(self):
        # A periodic triangular staircase is edge-stable but globally unequal.
        row = np.array([0, 1, 2, 3, 4, 3, 2, 1])
        x = np.tile(row, 8)
        before = x.copy()
        self.assertEqual(sweep(x, matchings(8), 1)[0], 0)
        np.testing.assert_array_equal(x, before)
        self.assertEqual(np.ptp(x), 4)

    def test_fluid_fourier_mode_and_mass(self):
        side = 16
        mode = np.tile(np.cos(2*np.pi*np.arange(side)/side), side)
        x = 100 + mode
        fluid_sweep(x, side)
        rho = 1-.2*(2-2*np.cos(2*np.pi/side))
        np.testing.assert_allclose(x, 100+rho*mode, atol=1e-12)
        self.assertAlmostEqual(x.sum(), 100*side*side, places=8)

    def test_broadcast_matches_independent_bfs(self):
        for side in (4, 8, 16):
            for p in (0, .25, .5):
                alive = failure_mask(side, 14, p)
                source = int(np.flatnonzero(alive)[0])
                adj = neighbors(side, alive)
                d = distances(adj, source)
                times, coverage, messages = broadcast(side, alive, source)
                np.testing.assert_array_equal(times, d)
                self.assertEqual(coverage[-1], np.count_nonzero(d>=0))
                self.assertEqual(messages, sum(len(adj[i]) for i in np.flatnonzero(d>=0)))
                if p == 0:
                    self.assertEqual(times.max(), side)

    def test_rule_tables_and_majority(self):
        original, corrected = [], []
        for n in range(7, -1, -1):
            l, c, r = (n >> 2)&1, (n >> 1)&1, n&1
            original.append(l ^ (c | r))
            corrected.append((c | r) & (not(l & c & r)))
        self.assertEqual(original, [0,0,0,1,1,1,1,0])
        self.assertEqual(corrected, [0,1,1,0,1,1,1,0])
        a = np.zeros((8, 8), int); a[0, 0] = 1
        nxt = sum(np.roll(a, k, axis) for axis in (0,1) for k in (-1,1)) >= 3
        self.assertFalse(nxt.any())

    def test_snake_token_cycle_is_local(self):
        for side in (4, 8, 16):
            cycle = [i*side+j for i in range(side)
                     for j in (range(side) if i%2==0 else range(side-1,-1,-1))]
            adj = neighbors(side)
            self.assertEqual(len(set(cycle)), side*side)
            for a, b in zip(cycle, cycle[1:]+cycle[:1]):
                self.assertIn(b, adj[a])

    def test_global_normalized_dispatch_respects_capacity(self):
        capacities = np.array([1,3,1,3,3,1],dtype=np.int64)
        x=np.zeros_like(capacities)
        allocate_jsw(x,capacities,capacities.sum(),np.array([4,0,2,5,1,3]))
        # Exactly one epoch of aggregate capacity should fill every capacity slot.
        np.testing.assert_array_equal(x,capacities)


if __name__ == '__main__':
    unittest.main(verbosity=2)
