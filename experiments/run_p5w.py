"""Matched experiments on the same people, demand, fire and stockout histories."""

from concurrent.futures import ProcessPoolExecutor
import pandas as pd
from src.planners.rl_dqn.bundles import trip_counts
from experiments.run_p5v import AUDIT_FIELDS as PREVIOUS_FIELDS, audit as audit_passage
from experiments.baseline_p5p import old, measure, stats, make_case
from experiments.train_p5w import HP, ROOT, POLICY, VALID, initial, ranking, run
from experiments.tune_p5w import DEV, variants, prev

RESULTS = ROOT / "results/p5w_finish.csv"
CHECK = ROOT / "results/p5w_holdout.csv"
ABLATION = ROOT / "results/p5w_ablation.csv"
REGRESSION = ROOT / "results/p5w_regression.csv"
KEY = ["seed", "mixed", "policy"]
AUDIT = ROOT / "results/p5w_audit.csv"
STRESS = prev.STRESS
HOLDOUT = range(370000, 370100)
PAIR = {prev.POLICY, POLICY}
POLICIES = PAIR | {prev.prev.prev.prev.POLICY, old.POLICY}
TRIPS = ["departures", "returns", "empty_returns", "multi", "paired", "unfinished"]


overview = prev.overview
# Include the two development cases that triggered an in-progress recheck.
REPLAY = (*DEV[:18], 350046, 350055)
FRESH = DEV[:30]


def evaluate(c, networks=None):
    m = bool(c.incoming)
    return run(c, variants(m)[HP["selected_w"][int(m)]], networks)[0]


def controls_for(c):
    base = prev.evaluate(c)
    p = prev.prev.prev.prev.evaluate(c)
    o = old.evaluate(c)
    measure(c, o)
    return base, [trip_counts(d, c.layout.floor.exit) for d in (base, p, o)]


AUDIT_FIELDS = PREVIOUS_FIELDS + [
    "extensions",
    "retained",
    "served",
    "productive",
    "recalls",
    "recalls_5v",
]


def audit(case, data, baseline):
    """Count a rescued order once, and only credit a pick delivered on that trip."""
    row = audit_passage(case, data)
    retained = served = productive = 0
    seen = set()
    active = {(t, i) for t, i, *_ in data["deadlines"]}
    for t, i, slot, *_ in data["extensions"]:
        if (t, i) not in active or (i, slot) in seen:
            continue
        seen.add((i, slot))
        retained += 1
        bot = data["robots"][i]
        stop = next(
            (
                u
                for u, f in enumerate(bot["frames"])
                if u > t
                and f[1] in ("queue", "drop", "charge", "plug_wait", "burn", "empty", "off")
            ),
            case.limit,
        )
        done = next(
            (
                kind
                for at, kind, p, *_ in bot["events"]
                if t < at <= stop and kind in ("pick", "fill") and p == slot
            ),
            None,
        )
        served += int(bool(done))
        productive += int(done == "fill" or (done == "pick" and bot["frames"][stop][1] == "drop"))
    return dict(
        row,
        extensions=len(data["extensions"]),
        retained=retained,
        served=served,
        productive=productive,
        recalls=len(set(map(tuple, data["fireRecalls"]))),
        recalls_5v=len(set(map(tuple, baseline["fireRecalls"]))),
    )


def pair(job):
    seed, controls = job
    c = make_case(seed)
    rows, web, ab = [], [], []
    for m in (True, False):
        if not m:
            c.incoming = {}
        data = evaluate(c)
        rows.append(data["metrics"])
        if controls is None:
            base, reference = controls_for(c)
            rows.extend(reference)
        else:
            rows.extend(controls[m])
            if seed in REPLAY or seed in HOLDOUT:
                base = prev.evaluate(c)
        if seed in HOLDOUT:
            data["metrics"].update(audit(c, data, base))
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
            frozen["policy"] = "5W frozen 5V"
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
            check = generate(HOLDOUT)[0]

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
            prefix="finish",
            selected=int(ranking(pd.read_csv(VALID)).index[0]),
        )
