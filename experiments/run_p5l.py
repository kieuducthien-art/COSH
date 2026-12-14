"""Pair 5L against 5K. Reuse identical timelines across fleet sizes, never fleet state."""

import json
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from itertools import product

import pandas as pd

from src.planners.rl_dqn.reserve import ReserveVehicle
from experiments import run_p5k as previous
from experiments.run_p5d import read_web
from experiments.run_p5h import WEB as SCENES
from experiments.train_p5l import (
    ROOT,
    POLICY,
    HISTORY,
    VALID,
    CONTROL,
    ReserveDispatch,
    Station,
    initial,
    make_case,
    ranking,
    rollout,
    settings,
)
from experiments.train_p5l import evaluate as simulate
from experiments.tune_p5l import TABLE, parameters

KEY = previous.KEY
RESULTS = ROOT / "results/p5l_reserve.csv"
STRESS = ROOT / "results/p5l_unseen.csv"
ABLATION = ROOT / "results/p5l_ablation.csv"
FROZEN = "5L frozen 5K"
WEB = {m: ROOT / f"docs/reserve-{label}.js" for m, label in [(True, "mixed"), (False, "pick")]}
frozen = lru_cache(maxsize=1)(initial)


def evaluate(case, z, n):
    return simulate(case, z, n, parameters(case, z, n), ReserveVehicle)


def probe(case, z, n):
    hp = parameters(case, z, n)
    agent = ReserveDispatch(frozen(), hp, Station(hp["rate"]))
    return rollout(case, z, n, FROZEN, agent, ReserveVehicle)[0]


def shift(job):
    i, z, s, new = job
    case = make_case(i, z, s, True)
    cartons = case.incoming
    rows, runs, frozen_rows = [], [], []
    for m, n in product((False, True), (1, 3)):
        case.incoming = cartons if m else {}
        data = evaluate(case, z, n)
        row = data["metrics"]
        rows.append(row)
        if new:
            rows.append(previous.evaluate(case, z, n)["metrics"])
            frozen_rows.extend([probe(case, z, n), row])
        elif s < 82000:
            runs.append(data)
    return rows, runs, frozen_rows


def publish(dashboard, runs, selected, ablation):
    hp = settings()
    five = dashboard.groupby(["robots", "mixed", "policy"], as_index=False).agg(
        count=("seed", "size"), delivered=("delivered", "mean"), fills=("fills", "mean")
    )
    cols = KEY + ["total", "zero", "minimum", "idle", "burned", "fills", "delivered", "mana_used"]
    safety = (
        dashboard.groupby("policy")
        .agg(
            n=("seed", "size"),
            minimum=("minimum", "min"),
            below=("minimum", lambda x: (x < 15).sum()),
            burned=("burned", "sum"),
            zero=("zero", "sum"),
        )
        .to_dict("index")
    )
    network = ablation.groupby(["robots", "mixed", "policy"], as_index=False)[
        ["delivered", "fills"]
    ].mean()
    for mixed in (True, False):
        scene = read_web(SCENES[mixed])["scene"]
        scene["policies"] = [previous.POLICY, POLICY]
        archive = dashboard[(dashboard.mixed == mixed) & (dashboard.seed >= 82000)]
        fresh = archive.seed >= hp["stress_start"]
        payload = dict(
            policy=POLICY,
            scene=scene,
            runs=runs[mixed],
            selected=selected,
            objectives=five.to_dict("records"),
            safetyStats=safety,
            network=network.to_dict("records"),
            buffer=hp["buffer_ticks"],
            interval=hp["interval"],
            episodes=hp["episodes"],
            weight=hp["q_weight"],
            gate=hp["gate"],
            doorBudget=hp["door_budget"],
            spread=hp["near_pace"],
            fireBuffer=hp["fire_buffer"],
            archive=archive.loc[~fresh, cols].to_dict("records"),
            unseen=archive.loc[fresh, cols].to_dict("records"),
        )
        WEB[mixed].write_text(
            "const reserveData = "
            + json.dumps(payload, separators=(",", ":"), allow_nan=False)
            + ";\n",
            encoding="utf8",
        )


def generate():
    hp = settings()
    validation = pd.read_csv(VALID)
    selected = int(ranking(validation).index[0])
    legacy = pd.concat([pd.read_csv(previous.RESULTS), pd.read_csv(previous.STRESS)])
    controls = legacy[legacy.policy == previous.POLICY]
    seeds = sorted(map(int, controls.seed.unique()))
    fresh = list(range(hp["stress_start"], hp["stress_start"] + hp["stress_seeds"]))
    assert set(seeds).isdisjoint(fresh)
    for path in [HISTORY, VALID, CONTROL, TABLE]:
        assert set(seeds + fresh).isdisjoint(pd.read_csv(path).seed)
    jobs = [(i, z, s, s in fresh) for s, i, z in product(seeds + fresh, range(2), ("near", "far"))]
    old, extra, ablation = [], [], []
    runs = {False: {}, True: {}}
    with ProcessPoolExecutor(hp["workers"]) as pool:
        for job, (rows, replays, pairs) in zip(jobs, pool.map(shift, jobs)):
            for data in replays:
                row = data["metrics"]
                key = "/".join(str(row[k]) for k in ("width", "fire", "seed", "robots"))
                runs[row["mixed"]][key] = data
            (extra if job[-1] else old).extend(rows)
            ablation.extend(pairs)
            for row in rows:
                if row["burned"] or row["zero"] or row["minimum"] < 12:
                    print("Review", row, flush=True)
            if (len(old) + len(extra)) % 160 == 0:
                print("Processed", len(old), len(extra), flush=True)
    main = pd.concat([controls, pd.DataFrame(old)], ignore_index=True).sort_values(KEY)
    unseen = pd.DataFrame(extra).sort_values(KEY)
    dashboard = pd.concat([main, unseen])
    assert not dashboard.duplicated(KEY).any()
    assert dashboard.groupby(KEY[:-1]).size().eq(2).all()
    main.to_csv(RESULTS, index=False)
    unseen.to_csv(STRESS, index=False)
    ab = pd.DataFrame(ablation)[
        KEY + ["delivered", "fills", "total", "burned", "zero", "minimum"]
    ].sort_values(KEY)
    ab.to_csv(ABLATION, index=False)
    publish(dashboard, runs, selected, ab)
    for part in [dashboard, unseen, ab]:
        print(
            part.groupby(["robots", "mixed", "policy"])[
                ["delivered", "fills", "burned", "zero", "total"]
            ]
            .mean()
            .round(4)
            .to_string()
        )


if __name__ == "__main__":
    generate()
