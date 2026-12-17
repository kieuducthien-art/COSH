"""Matched experiments on the same people, demand, fire and stockout histories."""

import json
from concurrent.futures import ProcessPoolExecutor
import pandas as pd
from experiments.baseline_p5p import old, measure, stats, make_case
from experiments.train_p5r import HP, ROOT, POLICY, VALID, initial, ranking, run
from experiments.tune_p5r import DEV, variants, prev, RISK

RESULTS = ROOT / "results/p5r_crossing.csv"
CHECK = ROOT / "results/p5r_holdout.csv"
ABLATION = ROOT / "results/p5r_ablation.csv"
REGRESSION = ROOT / "results/p5r_regression.csv"
KEY = ["seed", "mixed", "policy"]
STRESS = tuple(dict.fromkeys((*RISK, *prev.STRESS, *range(220100, 220200))))
HOLDOUT = range(240000, 240200)
PAIR = {prev.POLICY, POLICY}
POLICIES = PAIR | {prev.prev.POLICY, old.POLICY}
overview = prev.overview
REPLAY = DEV[:20]
FRESH = DEV[:30]


def evaluate(c, networks=None):
    m = bool(c.incoming)
    return run(c, variants(m)[HP["selected_r"][int(m)]], networks)[0]


def pair(job):
    seed, controls = job
    c = make_case(seed)
    rows, web, ab = [], [], []
    for m in (True, False):
        if not m:
            c.incoming = {}
        data = evaluate(c)
        rows.append(data["metrics"])
        if controls is not None:
            rows.extend(controls[m])
        else:
            rows.extend(
                [
                    prev.evaluate(c)["metrics"],
                    prev.prev.evaluate(c)["metrics"],
                    measure(c, old.evaluate(c)),
                ]
            )
        if seed in REPLAY:
            base = prev.evaluate(c)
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
            frozen["policy"] = "5R frozen 5Q"
            ab.extend([data["metrics"], frozen])
    return rows, web, ab


def publish(d, check, ab, web, stress):
    for frame, seeds in ((d, DEV), (check, HOLDOUT), (stress, STRESS)):
        assert set(frame.seed) == set(seeds)
        assert set(frame.policy) == POLICIES
        assert not frame.duplicated(KEY).any() and len(frame) == 8 * len(seeds)
        assert frame.groupby(KEY[:-1]).distance.nunique().eq(1).all()
        assert (
            not frame.loc[frame.policy == POLICY, ["burned", "depleted", "zero"]].to_numpy().any()
        ), "Investigate safety failures before refreshing the dashboard"
    selected = int(ranking(pd.read_csv(VALID)).index[0])
    summary = overview(d, check, stress)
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
            policies=[prev.POLICY, POLICY], selected=selected, episodes=HP["episodes"], buffer=22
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
            baseline=dict(policy=prev.POLICY, runs=base),
            interval=HP.get("interval", 10),
            episodes=HP["episodes"],
            selected=selected,
            overview=[r for r in summary if r["policy"] in PAIR],
            history=[r for r in summary if r["policy"] not in PAIR],
            network=ab.groupby(["mixed", "policy"], as_index=False)[
                ["delivered", "fills", "mana_used"]
            ]
            .mean()
            .to_dict("records"),
            archive=d.loc[
                (d.mixed == m) & ~d.seed.isin(REPLAY) & d.policy.isin(PAIR), cols
            ].to_dict("records"),
            unseen=check.loc[(check.mixed == m) & check.policy.isin(PAIR), cols].to_dict("records"),
        )
        js = json.dumps(data, allow_nan=False, separators=(",", ":"))
        (ROOT / f"docs/crossing-{mode}.js").write_text(f"const gateData = {js};\n", encoding="utf8")


def generate(seeds):
    # Preserve the exact 5Q controls for development and regression. All
    # independent shifts run all four policies here, with no cached results.
    cache = {}
    if seeds is not HOLDOUT:
        saved = pd.concat([pd.read_csv(p) for p in (prev.RESULTS, prev.CHECK, prev.REGRESSION)])
        for seed, d in saved[saved.seed.isin(seeds)].groupby("seed"):
            assert len(d) == 6 and set(d.policy) == POLICIES - {POLICY}
            cache[seed] = {m: g.to_dict("records") for m, g in d.groupby("mixed")}
    jobs = [(s, cache.get(s)) for s in seeds]
    web, rows, ab = [], [], []
    with ProcessPoolExecutor(10) as pool:
        for a, b, c in pool.map(pair, jobs):
            rows.extend(a)
            web.extend(b)
            ab.extend(c)
            if len(rows) % 200 == 0:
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
        stress = generate(STRESS)[0]
        save(stress, REGRESSION)
    if "--stress" not in sys.argv:
        d, ab, web = generate(DEV)
        save(d, RESULTS)
        save(ab, ABLATION)
        if "--publish" in sys.argv:
            check = pd.read_csv(CHECK)
        else:
            check = generate(HOLDOUT)[0]
            save(check, CHECK)
        publish(d, check, ab, web, stress)
