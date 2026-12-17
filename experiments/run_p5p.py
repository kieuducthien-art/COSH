"""Matched experiments on the same people, demand, fire and stockout histories."""

import json
from concurrent.futures import ProcessPoolExecutor
import pandas as pd
from experiments.baseline_p5p import old, DEV, measure, stats, make_case
from experiments.train_p5p import HP, ROOT, POLICY, VALID, initial, ranking, run
from experiments.tune_p5p import variants

RESULTS = ROOT / "results/p5p_flow.csv"
CHECK = ROOT / "results/p5p_holdout.csv"
ABLATION = ROOT / "results/p5p_ablation.csv"
REGRESSION = ROOT / "results/p5p_regression.csv"
KEY = ["seed", "mixed", "policy"]
STRESS = (
    *range(187000, 187200),
    *range(186000, 186200),
    *range(185000, 185200),
    *range(184000, 184200),
    *range(183000, 183200),
    *range(182000, 182100),
    *range(181000, 181300),
    *range(180000, 180200),
    *range(173000, 173100),
    62006,
    114015,
    144006,
    164023,
    164024,
    166019,
    168041,
)
HOLDOUT = range(188000, 188200)
REPLAY = DEV[:20]
FRESH = DEV[:30]


def evaluate(c, networks=None):
    m = bool(c.incoming)
    return run(c, variants(m)[HP["selected_p"][int(m)]], networks)[0]


def pair(seed):
    # During development a cached control arm may be supplied for regression.
    cached = isinstance(seed, tuple)
    if cached:
        seed, reference = seed
    c = make_case(seed)
    rows, web, ab = [], [], []
    for m in (True, False):
        if not m:
            c.incoming = {}
        data = evaluate(c)
        if cached:
            rows.extend([data["metrics"], reference[m]])
            continue
        base = old.evaluate(c)
        rows.extend([data["metrics"], measure(c, base)])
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
            frozen["policy"] = "5P frozen 5O"
            ab.extend([data["metrics"], frozen])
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
                        detections=int(d.detections.sum()),
                        close=int(d.close.sum()),
                        reroutes=int(d.reroutes.sum()),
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
        source = (ROOT / f"docs/gate-{mode}.js").read_text(encoding="utf8")
        scene = json.loads(source.split("=", 1)[1].strip().rstrip(";"))["scene"]
        scene["config"].update(seeds=len(REPLAY), fires=["near"])
        scene.update(
            policies=[old.POLICY, POLICY], selected=selected, episodes=HP["episodes"], buffer=22
        )
        cases = scene["maps"][0]["cases"] = []
        base, new = {}, {}
        for mixed, s, a, b in web:
            if mixed != m:
                continue
            cases.append(s)
            k = f"120/near/{s['seed']}/3"
            base[k], new[k] = a, b
        example = max(
            (r["metrics"] for r in new.values()),
            key=lambda r: (
                bool(r["delivered"] and (r["fills"] or not m)),
                r["reroutes"],
                r["delivered"],
            ),
        )
        assert len(new) == len(REPLAY)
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
            example=example["seed"],
            holdout=len(HOLDOUT),
            stress=len(STRESS),
            independentNote=f"Seed {HOLDOUT[0]}–{HOLDOUT[-1]} được giữ riêng. Không dùng các ca này để học hay điều chỉnh luật. Kết quả an toàn chỉ áp dụng cho mô phỏng đã chạy.",
            policy=POLICY,
            runs=new,
            baseline=dict(policy=old.POLICY, runs=base),
            interval=HP.get("interval", 10),
            episodes=HP["episodes"],
            selected=selected,
            overview=overview(d, check, stress),
            network=ab.groupby(["mixed", "policy"], as_index=False)[
                ["delivered", "fills", "mana_used"]
            ]
            .mean()
            .to_dict("records"),
            archive=d.loc[(d.mixed == m) & ~d.seed.isin(REPLAY), cols].to_dict("records"),
            unseen=check.loc[check.mixed == m, cols].to_dict("records"),
        )
        js = json.dumps(data, allow_nan=False, separators=(",", ":"))
        (ROOT / f"docs/flow-{mode}.js").write_text(f"const gateData = {js};\n", encoding="utf8")


def generate(seeds):
    web, rows, ab = [], [], []
    with ProcessPoolExecutor(10) as pool:
        for a, b, c in pool.map(pair, seeds):
            rows.extend(a)
            web.extend(b)
            ab.extend(c)
            if len(rows) % 100 == 0:
                print(len(rows), flush=True)
    d = pd.DataFrame(rows)
    print(stats(d).to_string())
    print(
        d[d.burned + d.zero > 0][
            ["policy", "mixed", "seed", "distance", "burned", "zero"]
        ].to_string(index=False)
    )
    return d, pd.DataFrame(ab), web


def save(frame, file):
    assert not frame.duplicated(KEY).any() and frame.groupby(KEY[:-1]).size().eq(2).all()
    frame.to_csv(file, index=False)


if __name__ == "__main__":
    import sys

    assert set(DEV).isdisjoint(HOLDOUT) and set(STRESS).isdisjoint(HOLDOUT)
    seeds = STRESS
    if "--reuse-control" in sys.argv:
        cached = pd.concat([pd.read_csv(REGRESSION), pd.read_csv(CHECK)])
        controls = {
            s: {r["mixed"]: r for r in part.to_dict("records")}
            for s, part in cached[cached.policy == old.POLICY].groupby("seed")
        }
        seeds = [(s, controls[s]) if s in controls else s for s in STRESS]
    stress = generate(seeds)[0]
    save(stress, REGRESSION)
    if "--stress" not in sys.argv:
        d, ab, web = generate(DEV)
        save(d, RESULTS)
        save(ab, ABLATION)
        check = generate(HOLDOUT)[0]
        save(check, CHECK)
        publish(d, check, ab, web, stress)
