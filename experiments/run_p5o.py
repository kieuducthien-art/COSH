"""Matched near-door evaluation. Reuse only verified 5N data and common scenarios."""

import json
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache

import pandas as pd

from experiments.train_p5o import HP, ROOT, POLICY, VALID, initial, prev, ranking, run, train
from experiments.tune_p5o import profiles

RESULTS = ROOT / "results/p5o_gate.csv"
CHECK = ROOT / "results/p5o_holdout.csv"
ABLATION = ROOT / "results/p5o_ablation.csv"
STRESS = (
    *range(164000, 164100),
    *range(165000, 165100),
    *range(166000, 166100),
    *range(167000, 167100),
    *range(168000, 168100),
)
REGRESSION = ROOT / "results/p5o_regression.csv"
HOLDOUT = range(169000, 169100)
KEY = ["seed", "mixed", "policy"]
FROZEN = "5O frozen 5N"
frozen = lru_cache(maxsize=1)(initial)


def control():
    d = pd.read_csv(prev.RESULTS)
    return d[d.fire == "near"].copy()


def evaluate(c, networks=None):
    m = bool(c.incoming)
    return run(c, profiles(m)[HP["chosen"][int(m)]], networks)[0]


def pair(seed):
    c = train.make_case(1, "near", seed, True)
    distance = min(
        abs(y - c.layout.floor.exit[0]) + abs(x - c.layout.floor.exit[1]) for y, x in c.frame(0)
    )
    rows, web, ab = [], [], []
    for m in [True, False]:
        if not m:
            c.incoming = {}
        data = evaluate(c)
        row = dict(distance=distance, **data["metrics"])
        rows.append(row)
        if seed in HOLDOUT or seed in STRESS:
            rows.append(dict(distance=distance, **prev.evaluate(c, "near")["metrics"]))
        if seed < 82000:
            web.append(data)
        if seed in prev.FRESH:
            ref = evaluate(c, frozen())["metrics"]
            ref["policy"] = FROZEN
            ab.extend([row, dict(distance=distance, **ref)])
    return rows, web, ab


def overview(main, check, stress):
    table = []
    for name, group in [("all", main), ("holdout", check), ("stress", stress)]:
        for region, sample in [
            ("near", group),
            ("close", group[group.distance <= 12]),
            ("outer", group[group.distance > 12]),
        ]:
            for (policy, m), d in sample.groupby(["policy", "mixed"]):
                table.append(
                    dict(
                        scope=name,
                        fire=region,
                        policy=policy,
                        mixed=bool(m),
                        count=len(d),
                        g=d.delivered.mean(),
                        f=d.fills.mean(),
                        cartons=int(d.fills.sum()),
                        total=d.total.mean(),
                        mana=d.mana_used.mean(),
                        turn=d.turn_cost.mean(),
                        minimum=float(d.minimum.min()),
                        zero=int(d.zero.sum()),
                        burned=int(d.burned.sum()),
                        low=int((d.minimum < 19).sum()),
                        idle=int(d.idle.sum()),
                        yielding=d.yields.mean(),
                    )
                )
    return table


def publish(d, check, ab, web, stress):
    selected = int(ranking(pd.read_csv(VALID)).index[0])
    cols = KEY + [
        "robots",
        "width",
        "fire",
        "distance",
        "delivered",
        "fills",
        "total",
        "burned",
        "zero",
        "minimum",
        "idle",
        "mana_used",
    ]
    for m, mode in [(True, "mixed"), (False, "pick")]:
        old = (ROOT / f"docs/eco-{mode}.js").read_text(encoding="utf8")
        eco = json.loads(old.split("=", 1)[1].strip().rstrip(";"))
        scene = eco["scene"]
        wh = scene["maps"][0]
        wh["cases"] = [s for s in wh["cases"] if s["fire"] == "near"]
        wanted = {f"120/near/{s['seed']}/3" for s in wh["cases"]}
        base = {k: v for k, v in eco["runs"].items() if k in wanted}
        new = {f"120/near/{r['metrics']['seed']}/3": r for r in web if r["metrics"]["mixed"] == m}
        assert set(new) == set(base) == wanted
        reference = d.set_index(KEY)
        for replay in [*base.values(), *new.values()]:
            r = replay["metrics"]
            entry = reference.loc[tuple(r[k] for k in KEY)]
            assert all(
                entry[k] == r[k]
                for k in ["delivered", "fills", "mana_used", "burned", "minimum", "total"]
            )
        data = dict(
            scene=scene,
            policy=POLICY,
            runs=new,
            baseline=dict(policy=prev.POLICY, runs=base),
            interval=HP.get("interval", 10),
            episodes=HP["episodes"],
            selected=selected,
            overview=overview(d, check, stress),
            network=ab.groupby(["mixed", "policy"], as_index=False)[
                ["delivered", "fills", "mana_used"]
            ]
            .mean()
            .to_dict("records"),
            archive=d.loc[(d.mixed == m) & (d.seed >= 82000), cols].to_dict("records"),
            unseen=check.loc[check.mixed == m, cols].to_dict("records"),
        )
        js = json.dumps(data, allow_nan=False, separators=(",", ":"))
        (ROOT / f"docs/gate-{mode}.js").write_text(f"const gateData = {js};\n", encoding="utf8")


def generate():
    ref = control()
    seeds = sorted(ref.seed.unique().tolist())
    assert set(seeds).isdisjoint(HOLDOUT)
    web, rows, ab = [], [], []
    with ProcessPoolExecutor(11) as pool:
        for a, b, c in pool.map(pair, seeds + list(STRESS) + list(HOLDOUT)):
            rows.extend(a)
            web.extend(b)
            ab.extend(c)
            if len(rows) % 100 == 0:
                print(len(rows), flush=True)
    data = pd.DataFrame(rows)
    check = data[data.seed.isin(HOLDOUT)]
    stress = data[data.seed.isin(STRESS)]
    eco = data[data.seed.isin(seeds)]
    ref = ref.merge(eco[["seed", "mixed", "distance"]], on=["seed", "mixed"], validate="one_to_one")
    d = pd.concat([ref, eco], ignore_index=True)
    ab = pd.DataFrame(ab)
    for frame, file in [(d, RESULTS), (check, CHECK), (ab, ABLATION), (stress, REGRESSION)]:
        assert not frame.duplicated(KEY).any() and frame.groupby(KEY[:-1]).size().eq(2).all()
        frame.to_csv(file, index=False)
    publish(d, check, ab, web, stress)
    print(
        pd.DataFrame(overview(d, check, stress))
        .query("fire=='near'")
        .round(3)
        .to_string(index=False)
    )


if __name__ == "__main__":
    generate()
