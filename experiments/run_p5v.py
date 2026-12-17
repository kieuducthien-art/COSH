"""Matched experiments on the same people, demand, fire and stockout histories."""

from concurrent.futures import ProcessPoolExecutor
import pandas as pd
import math
from src.planners.rl_dqn.bundles import trip_counts
from experiments.audit_p5s import audit as movement_audit
from experiments.baseline_p5p import old, measure, stats, make_case
from experiments.train_p5v import HP, ROOT, POLICY, VALID, initial, ranking, run
from experiments.tune_p5v import DEV, variants, prev

RESULTS = ROOT / "results/p5v_passage.csv"
CHECK = ROOT / "results/p5v_holdout.csv"
ABLATION = ROOT / "results/p5v_ablation.csv"
REGRESSION = ROOT / "results/p5v_regression.csv"
KEY = ["seed", "mixed", "policy"]
AUDIT = ROOT / "results/p5v_audit.csv"
STRESS = prev.STRESS
HOLDOUT = range(350000, 350100)
PAIR = {prev.POLICY, POLICY}
POLICIES = PAIR | {prev.prev.prev.POLICY, old.POLICY}
TRIPS = ["departures", "returns", "empty_returns", "multi", "paired", "unfinished"]


overview = prev.overview
REPLAY = DEV[:20]
FRESH = DEV[:30]


def evaluate(c, networks=None):
    m = bool(c.incoming)
    return run(c, variants(m)[HP["selected_v"][int(m)]], networks)[0]


def controls_for(c):
    base = prev.evaluate(c)
    p = prev.prev.prev.evaluate(c)
    o = old.evaluate(c)
    measure(c, o)
    return base, [trip_counts(d, c.layout.floor.exit) for d in (base, p, o)]


AUDIT_FIELDS = [
    "conflicts",
    "swaps",
    "planned",
    "followed",
    "completed",
    "predictions",
    "early_fire",
    "blocked_path",
]


def audit(case, data):
    """Post-rollout only. Never feed the outcome of a fire projection back to dispatch."""
    row = movement_audit(case, data)
    early = blocked = 0
    for t, _, face, critical, eta, arrival, _, path in data["deadlines"]:
        # Grid fire grows monotonically. Test the entire proposed egress,
        # excluding the fireproof dock, at predicted passage times.
        segment = (face,) + path[:-1]
        start = t + arrival - segment.index(critical)
        assert t <= start and start + len(segment) - 1 <= case.limit
        early += int(critical in case.frame(min(case.limit, t + int(math.ceil(eta)) - 1)))
        blocked += int(any(cell in case.frame(start + j) for j, cell in enumerate(segment)))
    row.update(predictions=len(data["deadlines"]), early_fire=early, blocked_path=blocked)
    return row


def pair(job):
    seed, controls = job
    c = make_case(seed)
    rows, web, ab = [], [], []
    for m in (True, False):
        if not m:
            c.incoming = {}
        data = evaluate(c)
        if seed in HOLDOUT:
            data["metrics"].update(audit(c, data))
        rows.append(data["metrics"])
        if controls is None:
            base, reference = controls_for(c)
            rows.extend(reference)
        else:
            rows.extend(controls[m])
            if seed in REPLAY:
                base = prev.evaluate(c)
        if seed in REPLAY:
            scene = dict(
                seed=seed,
                fire="near",
                items=list(c.items.items()),
                incoming=list(c.incoming.items()),
                people=c.people,
                waves=[
                    sorted(c.frame(t) - (c.frame(t - 1) if t else set()))
                    for t in range(c.limit + 1)
                ],
                stock=[c.when, c.stockout],
            )
            web.append((m, scene, base, data))
        if seed in FRESH:
            frozen = evaluate(c, initial())["metrics"]
            frozen["policy"] = "5V frozen 5U"
            ab.extend([data["metrics"], frozen])
    return rows, web, ab


def generate(seeds, source=None):
    cache = {}
    if source is not None:
        saved = pd.read_csv(source)
        saved = saved[saved.policy.isin(POLICIES)]
        for seed, d in saved[(saved.policy != POLICY) & saved.seed.isin(seeds)].groupby("seed"):
            assert len(d) == 6 and set(d.policy) == POLICIES - {POLICY}
            cache[seed] = {m: g.to_dict("records") for m, g in d.groupby("mixed")}
    jobs = [(s, cache.get(s)) for s in seeds]
    web, rows, ab = [], [], []
    with ProcessPoolExecutor(HP["workers"]) as pool:
        for a, b, c in pool.map(pair, jobs):
            rows.extend(a)
            web.extend(b)
            ab.extend(c)
            if len(rows) % 200 == 0:
                print(len(rows), flush=True)
    d = pd.DataFrame(rows)
    print(stats(d).to_string())
    print(d.groupby(["mixed", "policy"])[TRIPS].sum().to_string())
    print(
        d[d.burned + d.zero > 0][
            ["policy", "mixed", "seed", "distance", "burned", "zero"]
        ].to_string(index=False)
    )
    return d, pd.DataFrame(ab), web


def save(frame, file):
    assert (
        not frame.duplicated(KEY).any()
        and frame.groupby(KEY[:-1]).size().eq(2 if file == ABLATION else 4).all()
    )
    frame.to_csv(file, index=False)


if __name__ == "__main__":
    import sys

    assert set(DEV).isdisjoint(HOLDOUT) and set(STRESS).isdisjoint(HOLDOUT)
    if "--publish" in sys.argv or "--reuse-stress" in sys.argv:
        stress = pd.read_csv(REGRESSION)
        assert (
            set(stress.seed) == set(STRESS)
            and not stress.loc[stress.policy == POLICY, ["burned", "zero", "depleted"]]
            .to_numpy()
            .any()
        )
    else:
        stress = generate(STRESS, prev.REGRESSION if "--reuse-controls" in sys.argv else None)[0]
        save(stress, REGRESSION)
        assert (
            not stress.loc[stress.policy == POLICY, ["burned", "zero", "depleted"]].to_numpy().any()
        )
    if "--stress" not in sys.argv:
        if "--reuse-dev" in sys.argv:
            d, ab = pd.read_csv(RESULTS), pd.read_csv(ABLATION)
            web = generate(REPLAY, prev.CHECK)[2]
        else:
            d, ab, web = generate(DEV, prev.CHECK if "--reuse-controls" in sys.argv else None)
            save(d, RESULTS)
            save(ab, ABLATION)
        if "--publish" in sys.argv:
            check = pd.read_csv(CHECK)
        else:
            source = None
            if "--holdout-controls" in sys.argv:
                source = sys.argv[sys.argv.index("--holdout-controls") + 1]
            check = generate(HOLDOUT, source)[0]

            extra = AUDIT_FIELDS
            audit_rows = check.loc[check.policy == POLICY, KEY + extra].copy()
            audit_rows[extra] = audit_rows[extra].astype(int)
            audit_rows.to_csv(AUDIT, index=False)
            check = check.drop(columns=extra)
            save(check, CHECK)
        from experiments.publish_bundles import publish

        publish(
            d,
            check,
            ab,
            web,
            stress,
            stage=sys.modules[__name__],
            audit_path=AUDIT,
            prefix="passage",
            selected=int(ranking(pd.read_csv(VALID)).index[0]),
        )
