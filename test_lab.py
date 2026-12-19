"""Exhaustive small-graph checks independent of the production traversal."""
from dataclasses import replace
from math import hypot
from pathlib import Path
import subprocess
import sys
import unittest

from cases import NAMES, example, suite
from lab import summarize


def reference(net, selected, failed):
    """Transitive closure by bit rows, then floating-point geometry."""
    paths = [1 << i for i in range(len(net.stations))]
    active = [edge for j, edge in enumerate(net.tree) if j != failed]
    active += [net.spares[j] for j in selected]
    for u, v, _ in active:
        paths[u] |= 1 << v
        paths[v] |= 1 << u
    for pivot in range(len(paths)):
        for row in range(len(paths)):
            if paths[row] & (1 << pivot):
                paths[row] |= paths[pivot]
    live = {i for i in range(len(paths)) if paths[0] & (1 << i)}
    lost = []
    for j, (x, y) in enumerate(net.homes):
        if not any(i in live and r > 0 and hypot(x-a, y-b) <= r
                   for i, (a, b, r) in enumerate(net.stations)):
            lost.append(j)
    return live, lost


def weight(net, selected):
    if selected is None:
        return None
    return sum(edge[2] for i, edge in enumerate(net.spares) if i in selected)


class RestorationTests(unittest.TestCase):
    def exhaustive(self, g):
        cuts = range(len(g.tree))
        feasible = [[] for _ in cuts]
        robust = []
        for mask in range(1 << len(g.spares)):
            selected = frozenset(i for i in range(len(g.spares)) if mask >> i & 1)
            cost = weight(g, selected)
            self.assertEqual(g.cost(selected), cost)
            self.assertEqual(g.normal_cost(selected),
                             sum(w for _, _, w in g.tree) +
                             sum(r**2 for _, _, r in g.stations) + cost)
            ok = True
            for cut in cuts:
                live, missed = reference(g, selected, cut)
                self.assertEqual(g.reachable(selected, cut), live)
                self.assertEqual(g.lost(selected, cut), missed)
                if not missed:
                    feasible[cut].append((cost, len(selected)))
                else:
                    ok = False
            if ok:
                robust.append(cost)

        for cut, options in enumerate(feasible):
            for method, limit in ((g.direct, 1), (g.restore, len(g.spares))):
                want = min((c for c, size in options if size <= limit), default=None)
                chosen = method(cut)
                self.assertEqual(weight(g, chosen), want)
                if chosen is not None:
                    self.assertLessEqual(len(chosen), limit)
                    self.assertFalse(reference(g, chosen, cut)[1])
        self.assertEqual(weight(g, g.optimum()), min(robust, default=None))
        for chosen in (g.union(), g.prune(), g.optimum()):
            self.assertEqual(chosen is None, not robust)
            if chosen is not None:
                for cut in cuts:
                    self.assertFalse(reference(g, chosen, cut)[1])
                for spare in chosen:
                    self.assertFalse(reference(g, chosen-{spare}, None)[1])

    def test_constructed_graphs(self):
        for name in NAMES:
            for radius in range(2, 9):
                with self.subTest(name=name, radius=radius):
                    self.exhaustive(example(name, radius))

    def test_seeded_graphs(self):
        for i, g in enumerate(suite()):
            with self.subTest(graph=i):
                self.exhaustive(g)

    def test_union_is_not_optimal(self):
        g = example()
        self.assertEqual(g.normal_cost(frozenset()), 18)
        self.assertEqual(g.cost(g.direct(0)), 7)
        self.assertEqual(g.cost(g.restore(0)), 3)
        self.assertEqual(g.cost(g.union()), 5)
        self.assertEqual(g.cost(g.optimum()), 4)

    def test_reverse_delete_can_discard_best_link(self):
        g = example("greedy")
        self.assertEqual(g.cost(g.prune()), 4)
        self.assertEqual(g.cost(g.optimum()), 3)

    def test_relay_and_unreachable(self):
        g = example("relay")
        self.assertIsNone(g.direct(0))
        self.assertEqual(g.restore(0), {0, 1})
        broken = example("bridge")
        self.assertIsNone(broken.restore(1))
        self.assertIsNone(broken.optimum())
        self.assertEqual(broken.lost(frozenset(), 1), [2])

    def test_radius_boundary_and_disconnected_coverage(self):
        g = example("bridge", 3)
        self.assertNotIn(2, g.reachable(frozenset(), 1))
        self.assertEqual(g.restore(1), frozenset())  # radius exactly 3
        self.assertEqual(g.normal_cost(frozenset()), 23)
        self.assertTrue(g.protects(g.optimum()))
        smaller = example("bridge", 2)
        self.assertEqual(smaller.lost(frozenset(), 1), [2])

    def test_reject_invalid_networks_and_indices(self):
        g = example()
        for bad in [dict(spares=((0, 1, 4),)), dict(spares=((0, 3, -1),)),
                    dict(spares=((1, 8, 3),)), dict(homes=((100, 99),)),
                    dict(stations=g.stations[:-1]+((4, 5, 1),)),
                    dict(tree=((0, 1, 1), (1, 2, 1), (2, 0, 1)), spares=())]:
            with self.assertRaises(ValueError):
                replace(g, **bad)
        with self.assertRaises(ValueError):
            g.restore(-1)
        with self.assertRaises(ValueError):
            g.cost({4})
        with self.assertRaises(ValueError):
            g.cost([1, 1])
        for method in (g.direct, g.restore):
            with self.assertRaises(ValueError):
                method(None)

    def test_cli_exit_status(self):
        def status(*args):
            return subprocess.run([sys.executable, "-B", str(Path(__file__).with_name("lab.py")),
                                   *args], capture_output=True, check=False).returncode
        self.assertEqual(status("--cut", "0"), 2)
        self.assertEqual(status("--case", "bridge", "--cut", "2", "--require-service"), 3)
        self.assertEqual(status("--case", "bridge", "--cut", "2",
                                "--require-service", "--radius", "3"), 0)

    def test_seed_snapshot(self):
        self.assertEqual(summarize(), dict(cases=48, cuts=158, direct=131, restored=144,
                                          already=43, feasible=35, union=263, prune=240,
                                          optimum=226))


if __name__ == "__main__":
    unittest.main()
