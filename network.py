"""Broadcast coverage on small synthetic graphs. All API indices start at zero."""
from dataclasses import dataclass
from heapq import heappush, heappop

Edge = tuple[int, int, int]
Choice = frozenset[int]


@dataclass(frozen=True)
class Network:
    """Tree stations come first. Other sites are silent cable relays."""
    stations: tuple[tuple[int, int, int], ...]  # x, y, radius
    homes: tuple[tuple[int, int], ...]
    tree: tuple[Edge, ...]
    spares: tuple[Edge, ...]

    @property
    def nodes(self):
        return len(self.stations)

    @property
    def terminals(self):
        return len(self.tree) + 1

    def __post_init__(self):
        if not 2 <= self.terminals <= self.nodes <= 10 or len(self.spares) > 10:
            raise ValueError("expected 2..10 sites and at most 10 spare links")
        for i, (x, y, r) in enumerate(self.stations):
            if not all(type(t) is int for t in (x, y, r)) or r < 0 or (i >= self.terminals and r):
                raise ValueError("integer coordinates, nonnegative radii and silent relays required")
        if not self.homes or any(len(h) != 2 or any(type(v) is not int for v in h)
                                 for h in self.homes):
            raise ValueError("expected at least one integer household coordinate")
        seen = set()
        for i, (a, b, weight) in enumerate(self.tree + self.spares):
            limit = self.terminals if i < len(self.tree) else self.nodes
            if not all(type(x) is int for x in (a, b, weight)):
                raise ValueError("integer endpoints and weights required")
            pair = min(a, b), max(a, b)
            if not 0 <= pair[0] < pair[1] < limit or weight <= 0 or pair in seen:
                raise ValueError("invalid link, weight or duplicate")
            seen.add(pair)
        if len(self.reachable(frozenset())) != self.terminals:
            raise ValueError("disconnected working tree")
        if self.lost(frozenset(), None):
            raise ValueError("normal coverage incomplete")

    def validate(self, selected: Choice, cut: int | None):
        if not isinstance(selected, (set, frozenset)):
            raise ValueError("use a set of distinct spare indices")
        if any(type(i) is not int or not 0 <= i < len(self.spares) for i in selected):
            raise ValueError("unknown spare")
        if cut is not None and (type(cut) is not int or not 0 <= cut < len(self.tree)):
            raise ValueError("unknown tree edge")

    def cost(self, selected: Choice) -> int:
        self.validate(selected, None)
        return sum(self.spares[i][2] for i in selected)

    def reachable(self, selected: Choice, cut: int | None = None) -> set[int]:
        self.validate(selected, cut)
        links = [e for i, e in enumerate(self.tree) if i != cut]
        links.extend(self.spares[i] for i in sorted(selected))
        adj = [[] for _ in range(self.nodes)]
        for a, b, _ in links:
            adj[a].append(b)
            adj[b].append(a)
        visited = {0}
        queue = [0]
        for node in queue:
            for dest in adj[node]:
                if dest not in visited:
                    visited.add(dest)
                    queue.append(dest)
        return visited

    def normal_cost(self, selected: Choice) -> int:
        return (sum(r*r for _, _, r in self.stations)
                + sum(w for _, _, w in self.tree) + self.cost(selected))

    def lost(self, selected: Choice, cut: int | None) -> list[int]:
        visited = self.reachable(selected, cut)
        live = [self.stations[i] for i in visited if self.stations[i][2] > 0]
        return [i for i, (x, y) in enumerate(self.homes)
                if not any((x-a)**2 + (y-b)**2 <= r*r for a, b, r in live)]

    def direct(self, cut: int) -> Choice | None:
        """Permit only a single spare between the two surviving terminal groups."""
        if cut is None:
            raise ValueError("a tree cut is required")
        if not self.lost(frozenset(), cut):
            return frozenset()
        valid = [(w, i) for i, (_, _, w) in enumerate(self.spares)
                 if not self.lost(frozenset({i}), cut)]
        return frozenset({min(valid)[1]}) if valid else None

    def restore(self, cut: int) -> Choice | None:
        """Contract each tree component implicitly via multi-source Dijkstra."""
        if cut is None:
            raise ValueError("a tree cut is required")
        if not self.lost(frozenset(), cut):
            return frozenset()
        left = self.reachable(frozenset(), cut)
        right = set(range(self.terminals)) - left
        adj = [[] for _ in range(self.nodes)]
        for i, (a, b, w) in enumerate(self.spares):
            adj[a].append((b, w, i))
            adj[b].append((a, w, i))
        # Prefer fewer switches, then lexicographic path order at equal cost.
        heap = []
        for a in left:
            heappush(heap, (0, 0, (), a))
        settled = set()
        while heap:
            weight, hops, path, a = heappop(heap)
            if a in settled:
                continue
            settled.add(a)
            if a in right:
                return frozenset(path)
            for b, w, i in adj[a]:
                if b not in settled:
                    heappush(heap, (weight + w, hops + 1, path + (i,), b))
        return None

    def protects(self, selected: Choice) -> bool:
        # Loss of a spare alone always leaves the original tree intact.
        return all(not self.lost(selected, i) for i in range(len(self.tree)))

    def union(self) -> Choice | None:
        paths = [self.restore(i) for i in range(len(self.tree))]
        if any(p is None for p in paths):
            return None
        return frozenset().union(*paths)

    def prune(self) -> Choice | None:
        """Feasible heuristic: start with every spare, delete expensive links first."""
        kept = frozenset(range(len(self.spares)))
        if not self.protects(kept):
            return None
        for i in sorted(kept, key=lambda j: (-self.spares[j][2], j)):
            if self.protects(kept - {i}):
                kept = kept - {i}
        return kept

    def optimum(self) -> Choice | None:
        """Minimum protected spare set, branching on a currently exposed cut."""
        best = self.prune()
        if best is None:
            return None
        visited = set()

        def search(selected):
            nonlocal best
            if selected in visited or self.cost(selected) >= self.cost(best):
                return
            visited.add(selected)
            for i in range(len(self.tree)):
                if self.lost(selected, i):
                    side = self.reachable(selected, i)
                    # Every feasible extension must cross this partition.
                    for j, (a, b, _) in enumerate(self.spares):
                        if (a in side) != (b in side):
                            search(selected | {j})
                    return
            best = selected

        search(frozenset())
        return best
