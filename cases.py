"""Constructed examples and a deterministic, synthetic stress suite."""
from itertools import combinations
from random import Random
from network import Network

SEED = 2027
COUNT = 48
NAMES = ("shared", "relay", "bridge", "greedy")


def example(name="shared", radius=2):
    if name not in NAMES:
        raise ValueError("unknown case")
    # A is the source. R is a silent cable junction.
    sites = ((0, 0, 2), (4, 0, radius), (8, 0, 2), (4, 5, 0))
    homes = ((0, 1), (4, 2), (7, 0))
    tree = ((0, 1, 3), (1, 2, 3))
    ties = ((0, 3, 2), (1, 3, 1), (2, 3, 2))
    if name == "bridge":
        ties = ties[:2]
    if name in ("shared", "greedy"):
        ties += ((0, 2, 7 if name == "shared" else 3),)
    return Network(sites, homes, tree, ties)


def suite(seed=SEED):
    rng = Random(seed)
    for _ in range(COUNT):
        n = rng.randint(3, 6)
        sites = tuple((4*i, rng.randint(-1, 1), rng.randint(1, 5)) for i in range(n))
        homes = tuple((x, y+1) for x, y, _ in sites)
        sites += ((2, 6, 0), (10, 6, 0))
        tree = tuple((rng.randrange(i), i, rng.randint(1, 8)) for i in range(1, n))
        used = {(a, b) for a, b, _ in tree}
        pool = [p for p in combinations(range(n+2), 2) if p not in used]
        edges = rng.sample(pool, rng.randint(2, min(8, len(pool))))
        spares = tuple((a, b, rng.randint(1, 9)) for a, b in edges)
        yield Network(sites, homes, tree, spares)
