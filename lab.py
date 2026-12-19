"""Offline broadcast restoration experiment. No external data or dependencies."""
import argparse
from cases import COUNT, NAMES, SEED, example, suite


def summarize(seed=SEED):
    totals = dict(cases=COUNT, cuts=0, direct=0, restored=0, already=0,
                  feasible=0, union=0, prune=0, optimum=0)
    for net in suite(seed):
        for i in range(len(net.tree)):
            totals["cuts"] += 1
            totals["already"] += not net.lost(frozenset(), i)
            totals["direct"] += net.direct(i) is not None
            totals["restored"] += net.restore(i) is not None
        optimal = net.optimum()
        if optimal is not None:
            totals["feasible"] += 1
            for method in ("union", "prune", "optimum"):
                totals[method] += net.cost(getattr(net, method)())
    return totals


def describe(net, selected):
    if selected is None:
        return "infeasible"
    edges = [str(i+1) for i in sorted(selected)]
    return f"spares=[{', '.join(edges)}] extra={net.cost(selected)}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=NAMES)
    parser.add_argument("--radius", type=int, choices=range(2, 9),
                        help="middle station radius")
    parser.add_argument("--cut", type=int, choices=(1, 2))
    parser.add_argument("--suite", action="store_true", help="run the fixed graph family")
    parser.add_argument("--seed", type=int, help="suite seed")
    parser.add_argument("--require-service", action="store_true",
                        help="return 3 if the selected cut cannot be repaired")
    args = parser.parse_args()
    if args.suite:
        if args.require_service or args.case or args.radius or args.cut:
            parser.error("--suite takes only --seed")
        seed = SEED if args.seed is None else args.seed
        print("seed", seed, summarize(seed))
        return 0
    if args.seed is not None:
        parser.error("--seed requires --suite")
    case = args.case or "shared"
    g = example(case, args.radius or 2)
    cut = (args.cut or 1) - 1
    print(f"{case} | normal={g.normal_cost(frozenset())} | tree cut={cut+1}")
    for i, (u, v, w) in enumerate(g.spares, 1):
        print(f"  spare {i}: {'ABCR'[u]}-{'ABCR'[v]} weight={w}")
    print("Immediate lost homes (1-based):", [h+1 for h in g.lost(frozenset(), cut)])
    plan = g.restore(cut)
    print("One link:", describe(g, g.direct(cut)))
    print("Multihop:", describe(g, plan))
    final = plan if plan is not None else frozenset()
    print("Reachable sites:", "".join("ABCR"[i] for i in sorted(g.reachable(final, cut))))
    print("Homes served:", len(g.homes)-len(g.lost(final, cut)), "/", len(g.homes))
    print("Advance protection for every single cut:")
    for name in ("union", "prune", "optimum"):
        selected = getattr(g, name)()
        suffix = "" if selected is None else f" normal={g.normal_cost(selected)}"
        print(f"  {name:<8} {describe(g, selected)}{suffix}")
    return 3 if args.require_service and plan is None else 0


if __name__ == "__main__":
    raise SystemExit(main())
