"""Matched experiments on the same people, demand, fire and stockout histories."""

from concurrent.futures import ProcessPoolExecutor
import pandas as pd
from src.planners.rl_dqn.bundles import trip_counts
from experiments.baseline_p5p import old, measure, stats, make_case
from experiments.train_p5t import HP, ROOT, POLICY, VALID, initial, ranking, run
from experiments.tune_p5t import DEV, variants, prev

RESULTS = ROOT / "results/p5t_routes.csv"
CHECK = ROOT / "results/p5t_holdout.csv"
ABLATION = ROOT / "results/p5t_ablation.csv"
REGRESSION = ROOT / "results/p5t_regression.csv"
KEY = ["seed", "mixed", "policy"]
PILOT = ROOT / "results/p5t_pilot.csv"
INTERIM = ROOT / "results/p5t_interim.csv"
STRESS = (*prev.STRESS, *range(290000, 290100), *range(300000, 300100))
HOLDOUT = range(310000, 310100)
PAIR = {prev.POLICY, POLICY}
POLICIES = PAIR | {prev.prev.POLICY, old.POLICY}
TRIPS = ["departures", "returns", "empty_returns", "multi", "paired", "unfinished"]


def overview(main, check, stress):
    table = prev.prev.overview(main, check, stress)
    for r in table:
        d = {"all": main, "holdout": check, "stress": stress}[r["scope"]]
        group = d[(d.policy == r["policy"]) & (d.mixed == r["mixed"])]
        if r["fire"] != "near":
            group = group[(group.distance <= 12) == (r["fire"] == "close")]
        r.update({k: int(group[k].sum()) for k in TRIPS})
        r["delivery_per_mana"] = 100 * group.delivered.sum() / max(1, group.mana_used.sum())
    return table


REPLAY = DEV[:20]
FRESH = DEV[:30]


def evaluate(c, networks=None):
    m = bool(c.incoming)
    return run(c, variants(m)[HP["selected_t"][int(m)]], networks)[0]


def controls_for(c):
    base = prev.evaluate(c)
    p = prev.prev.evaluate(c)
    o = old.evaluate(c)
    measure(c, o)
    return base, [trip_counts(d, c.layout.floor.exit) for d in (base, p, o)]


def pair(job):
    seed, controls = job
    c = make_case(seed)
    rows, web, ab = [], [], []
    for m in (True, False):
        if not m:
            c.incoming = {}
        data = evaluate(c)
        if seed in HOLDOUT:
            from experiments.audit_p5t import audit

            data["metrics"].update(audit(c, data))
        rows.append(data["metrics"])
        if controls is None or seed in REPLAY:
            base, reference = controls_for(c)
            rows.extend(reference)
        else:
            rows.extend(controls[m])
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
            frozen["policy"] = "5T frozen 5S"
            ab.extend([data["metrics"], frozen])
    return rows, web, ab


def publish(d, check, ab, web, stress):
    import sys
    from experiments.audit_p5t import AUDIT
    from experiments.publish_bundles import publish as export
    export(d,check,ab,web,stress,stage=sys.modules[__name__],audit_path=AUDIT,prefix="routes",selected=int(ranking(pd.read_csv(VALID)).index[0]))


def generate(seeds, source=None):
    cache = {}
    if source is not None:
        saved = pd.read_csv(source)
        if source == prev.REGRESSION:
            saved = pd.concat([saved, pd.read_csv(PILOT), pd.read_csv(INTERIM)])
        saved = saved[saved.policy.isin(POLICIES)]
        for seed, d in saved[(saved.policy != POLICY) & saved.seed.isin(seeds)].groupby("seed"):
            assert len(d) == 6 and set(d.policy) == POLICIES - {POLICY}
            cache[seed] = {m: g.to_dict("records") for m, g in d.groupby("mixed")}
    jobs = [(s, cache.get(s)) for s in seeds]
    web, rows, ab = [], [], []
    with ProcessPoolExecutor(5) as pool:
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
            web = [entry for seed in REPLAY for entry in pair((seed, None))[1]]
        else:
            d, ab, web = generate(DEV, prev.CHECK if "--reuse-controls" in sys.argv else None)
            save(d, RESULTS)
            save(ab, ABLATION)
        if "--publish" in sys.argv:
            check = pd.read_csv(CHECK)
        else:
            check = generate(HOLDOUT)[0]
            from experiments.audit_p5t import AUDIT

            extra = ["conflicts", "swaps", "planned", "followed", "completed"]
            audit_rows = check.loc[check.policy == POLICY, KEY + extra].copy()
            audit_rows[extra] = audit_rows[extra].astype(int)
            audit_rows.to_csv(AUDIT, index=False)
            check = check.drop(columns=extra)
            save(check, CHECK)
        publish(d, check, ab, web, stress)
