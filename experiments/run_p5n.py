"""Evaluate on 220 historical and 30 new large-warehouse seeds. Publish both replays."""

from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from itertools import product
import json
import pandas as pd

from experiments.baseline_p5n import BASE, FRESH, ROOT, baseline, seeds, old
from experiments.train_p5n import initial, models, run, train, VALID, ranking, HP, POLICY
from experiments.tune_p5n import profile
from experiments.train_p5n import parameters

RESULTS = ROOT / "results/p5n_eco.csv"
ABLATION = ROOT / "results/p5n_ablation.csv"
FROZEN = "5N frozen 5M"
frozen = lru_cache(maxsize=1)(initial)
KEY = ["fire", "seed", "mixed"]


def evaluate(case, z, weights=None):
    hp = profile(z, bool(case.incoming), HP["profile"][z][int(bool(case.incoming))])
    data, agent, fleet = run(case, z, weights or models(), hp)
    data.update(
        capacityQ=agent.capacity_q,
        fireRecalls=agent.fire_recalls,
        safety=agent.safety,
        corridors=sorted(e for r in fleet for e in r.corridors),
        forecasts=agent.forecasts,
        reserve=hp["buffer_ticks"],
    )
    return data


def trial(job):
    z, s = job
    case = train.make_case(1, z, s, True)
    rows, replays, ab = [], [], []
    for m in (True, False):
        if not m:
            case.incoming = {}
        d = evaluate(case, z)
        row = d["metrics"]
        rows.append(row)
        if s < 82000:
            replays.extend([baseline(case, z), d])
        if s in FRESH:
            ref = evaluate(case, z, frozen())["metrics"]
            ref["policy"] = FROZEN
            ab.extend([ref, row])
    return rows, replays, ab


def overview(df):
    rows = []
    holdout = pd.read_csv(ROOT / "results/p5n_holdout.csv")
    assert set(df.seed).isdisjoint(holdout.seed)
    for scope, part in [("all", df), ("new", df[df.seed.isin(FRESH)]), ("holdout", holdout)]:
        for (policy, m), g in part.groupby(["policy", "mixed"]):
            for z in ("far", "near", "all"):
                d = g if z == "all" else g[g.fire == z]
                rows.append(
                    dict(
                        scope=scope,
                        policy=policy,
                        mixed=bool(m),
                        fire=z,
                        count=len(d),
                        g=float(d.delivered.mean()),
                        f=float(d.fills.mean()),
                        cartons=int(d.fills.sum()),
                        burned=int(d.burned.sum()),
                        minimum=float(d.minimum.min()),
                        zero=int(d.zero.sum()),
                        total=float(d.total.mean()),
                        mana=float(d.mana_used.mean()),
                        turn=float(d.turn_cost.mean()),
                        low=int((d.minimum < 18).sum()),
                        complete=int((d.fills == 6).sum()),
                    )
                )
    return rows


def publish(df, replays, ab):
    selected = int(ranking(pd.read_csv(VALID)).index[0])
    cols = old.KEY + [
        "total",
        "zero",
        "minimum",
        "idle",
        "burned",
        "fills",
        "delivered",
        "mana_used",
        "turn_cost",
    ]
    network = ab.groupby(["fire", "mixed", "policy"], as_index=False)[
        ["delivered", "fills", "mana_used"]
    ].mean()
    for m, mode in [(True, "mixed"), (False, "pick")]:
        archive = df[(df.mixed == m) & (df.seed >= 82000)]
        fresh = archive.seed.isin(FRESH)
        scene_file = ROOT / f"docs/reserve-{mode}.js"
        scene = json.loads(
            scene_file.read_text(encoding="utf8").split("=", 1)[1].strip().rstrip(";")
        )["scene"]
        scene["maps"] = [a for a in scene["maps"] if a["width"] == 120]
        scene["config"]["robot_counts"] = [3]
        data = dict(
            scene=scene,
            interval=parameters("far", m)["interval"],
            policy=POLICY,
            selected=selected,
            episodes=HP["episodes"],
            baseline=dict(policy=old.POLICY, runs={}),
            runs={},
            overview=overview(df),
            network=network.to_dict("records"),
            archive=archive.loc[~fresh, cols].to_dict("records"),
            unseen=archive.loc[fresh, cols].to_dict("records"),
        )
        for replay in replays:
            row = replay["metrics"]
            if row["mixed"] != m:
                continue
            key = "/".join(str(row[k]) for k in ("width", "fire", "seed", "robots"))
            dest = data if row["policy"] == POLICY else data["baseline"]
            dest["runs"][key] = replay
        assert len(data["runs"]) == len(data["baseline"]["runs"]) == len(scene["maps"][0]["cases"])
        js = json.dumps(data, separators=(",", ":"), allow_nan=False)
        (ROOT / f"docs/eco-{mode}.js").write_text(f"const ecoData = {js};\n", encoding="utf8")


if __name__ == "__main__":
    controls = pd.read_csv(BASE)
    rows, replays, ab = [], [], []
    with ProcessPoolExecutor(12) as pool:
        for chunk, runs, trial_ab in pool.map(trial, product(("far", "near"), seeds())):
            rows.extend(chunk)
            replays.extend(runs)
            ab.extend(trial_ab)
            if len(rows) % 100 == 0:
                pd.DataFrame(rows).to_csv(RESULTS, index=False)
                print(len(rows), flush=True)
    df = pd.concat([controls, pd.DataFrame(rows)], ignore_index=True)
    assert not df.duplicated(old.KEY).any()
    assert df.groupby(KEY).size().eq(2).all()
    for d in replays:
        row = d["metrics"]
        a = df.set_index(old.KEY).loc[tuple(row[k] for k in old.KEY)]
        assert all(row[k] == a[k] for k in ["total", "mana_used", "minimum", "turn_cost", "fills"])
    ab = pd.DataFrame(ab)
    ab.to_csv(ABLATION, index=False)
    publish(df, replays, ab)
    print(pd.DataFrame(overview(df)).round(3).to_string(index=False))
