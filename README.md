# Broadcast network restoration lab

A cable breaks between broadcast stations. Can every household still receive the signal? Compare adding a detour after the break with paying for redundancy in advance.

**The cheapest individual repairs can make an expensive backup plan.** In the example below, combining both repairs costs 5. Keeping just the two green links costs 4 and covers the same single failures.

![Broadcast tree and silent relay. Across 35 protectable graphs, extra cost is 263 for the union of repairs, 240 for reverse deletion and 226 for joint optimization.](comparison.svg)

[中文快速上手](QUICKSTART.zh-CN.md) · Python 3.12 · Standard library only · Offline CPU

```sh
python -B lab.py
python -B lab.py --suite --seed 2027
python -B -m unittest -v
python -B figure.py --check
```

Run from this directory. On systems where Python 3.12 is named `python3.12`, use that command throughout. Expect 9 passing tests. Regenerate the figure from the solver and suite with `python -B figure.py`.

## The counterexample

A, B and C sit at x = 0, 4 and 8 on a line. A supplies the broadcast. Each station has radius 2. Three households are at (0, 1), (4, 2) and (7, 0). R is a cable relay with no transmitter.

- Cut 1 removes A–B. A direct A–C spare costs 7. A–R–B costs 3.
- Cut 2 removes B–C. B–R–C costs 3. Together the two cheap detours use all three relay links, costing 2 + 1 + 2 = 5.
- With A–R and R–C active, either surviving tree edge brings B back into the network. B–R is unnecessary. The normal cost rises from 18 to 22 for full protection.

A second counterexample runs with `python -B lab.py --case greedy`. Lower the direct link cost from 7 to 3 and expensive-first deletion discards the best spare. It pays 4 while the exact search pays 3.

## Change one input

```sh
python -B lab.py --case bridge --cut 2
python -B lab.py --case bridge --cut 2 --radius 3
```

The first run loses household 3. No spare reaches C. The second run increases B's radius from 2 to 3, placing household 3 exactly on its boundary. C stays disconnected, yet all three homes receive service without switching. Normal cost increases from 18 to 23. For a repair that needs an idle relay, run `python -B lab.py --case relay --cut 1`.

## What the comparison counts

[The generator](cases.py) builds 48 small graphs with seed 2027. Each has 3–6 tree stations, two silent relays and 2–8 candidate links. Every tree link fails once in isolation. Graphs with more links contribute more trials. These are constructed scenarios with no failure probabilities.

| Reactive policy | Fully served after action | Of these, already served |
| --- | ---: | ---: |
| At most one added cable | 131 / 158 | 43 |
| Minimum extra weight via any available relays | 144 / 158 | 43 |

At fixed radii, 14 trials cannot restore full service. Only 35 of 48 graphs allow protection against every single failure. The extra weights below sum over **those same 35 graphs**. Infeasible graphs never receive a zero price.

| Proactive policy | Total extra cable weight |
| --- | ---: |
| Union of minimum-cost repairs | 263 |
| Delete expensive spares while preserving coverage | 240 |
| Joint minimum over spare sets | 226 |

Normal cost sums squared radii and active cable weights. Repair cost counts only newly activated links. Protection cost counts the spare set once, before a failure. All costs are dimensionless. A single failure of an enabled spare leaves the original tree intact. Household coverage uses a closed disk around each source-connected transmitter. The model omits propagation loss, interference, capacity, switching delay and simultaneous failures.

## Implementation and checks

[Network](network.py) accepts immutable tuples of stations `(x, y, radius)`, homes `(x, y)`, tree edges and spare edges `(u, v, weight)`. The tree spans consecutive site indices starting at source 0. Extra sites must be silent. Use positive integer weights, distinct undirected links and a normally covered network. Limits are ten sites and ten spares.

- The CLI numbers cuts, spares and homes from 1. The Python API uses zero-based indices. `restore(cut)` returns a frozen set of spare indices, an empty set if coverage survives, or `None` if impossible. `reachable(selected, cut)` and `lost(selected, cut)` expose station reachability and uncovered homes separately.
- A tree cut splits the original stations into two connected groups. If service is lost, a path between them is necessary and sufficient because idle relays cannot broadcast. Multi-source Dijkstra minimizes the new link weight. Ties prefer fewer links, then path index order.
- `optimum()` keeps the original tree and radii fixed. It starts with a feasible reverse-deletion bound. For a cut with a missed home, every feasible extension must cross the current source component boundary. Branching over those spares covers every possible improvement. Positive weights permit cost pruning. Worst-case search is exponential.
- [Independent tests](test_lab.py) enumerate every spare subset, compute transitive closure and check distances with `hypot`. They check 10,372 subset/cut pairs in the seeded suite plus four examples at seven radii. They also remove enabled spares one at a time. An alternative seed changes the exploratory suite only.
- Exit codes are 0 for a completed experiment, 1 for a failed test or stale figure, 2 for invalid CLI options and 3 for an infeasible selected repair with `--require-service`. The manual [regression workflow](.github/workflows/regression.yml) runs the tests and figure check with read-only repository access.

## Origin and scope

The broadcast setting was inspired by [ALGO ARTIS Programming Contest 2023, AHC020 A](https://atcoder.jp/contests/ahc020/tasks/ahc020_a?lang=en), credited to [terry_u16](https://atcoder.jp/posts/1047). The original task evaluates normal coverage and cost. Single-fault restoration, synthetic graphs and the comparisons here are separate experiments. No contest assets, judge code, submissions or scores are included.

Codex generated the code, scenarios, tests, figure and documentation and ran the checks locally. Independently reviewed and verified by the project author. No field data or hardware measurements were used. No license has been selected.
