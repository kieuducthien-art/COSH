"""Pair 5H with archived 5G on identical shifts, then test both on new seeds."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import json

import pandas as pd

from experiments import run_p5g as previous
from experiments.run_p5f import replay
from experiments.tune_p5h import calibrated
from experiments.priority_p5h import WEIGHTS as PRIORITY
from experiments.train_p5h import (
    ROOT,
    HISTORY,
    VALID,
    WEIGHTS,
    DeliveryDispatch,
    DeliveryVehicle,
    POLICY,
    DoubleDQN,
    Station,
    inputs,
    make_case,
    ranking,
    rollout,
)

RESULTS = ROOT / "results/p5h_delivery.csv"
STRESS = ROOT / "results/p5h_unseen.csv"
WEB = {False: ROOT / "docs/delivery-pick.js", True: ROOT / "docs/delivery-mixed.js"}
KEY = previous.KEY


@lru_cache
def models():
    return {k: DoubleDQN.load(path) for k, path in WEIGHTS.items()}


@lru_cache
def deployed(count):
    return {**calibrated(), **json.loads(PRIORITY.read_text(encoding="utf8"))[str(count)]}


def evaluate(case, zone, count, hp=None, nets=None):
    hp = hp or deployed(count)
    agent = DeliveryDispatch(nets or models(), hp, Station(hp["rate"]))
    row, fleet = rollout(case, zone, count, POLICY, agent, DeliveryVehicle)
    run = replay(case, row, agent, fleet)
    run["capacityQ"] = agent.capacity_q
    run["fireRecalls"] = agent.fire_recalls
    run["safety"] = agent.safety
    options = {(t, i): b for t, i, b in agent.bundles}
    run["bundles"] = [[t, i, *options[t, i][slot]] for t, i, slot, *_ in run["assignments"] if slot]
    return run


def shift(job):
    i, z, s, m, n, archive = job
    case = make_case(i, z, s, m)
    run = evaluate(case, z, n)
    if not archive:
        return [previous.evaluate(case, z, n)["metrics"], run["metrics"]]
    return run if s < 82000 else run["metrics"]


def summary(df):
    assert not df.duplicated(KEY).any() and df.groupby(KEY[:-1]).size().eq(2).all()
    print(
        df.groupby(["mixed", "robots", "policy"])
        .agg(
            delivered=("delivered", "mean"),
            total=("total", "mean"),
            fills=("fills", "mean"),
            burned=("burned", "sum"),
            idle=("idle", "sum"),
            zero=("zero", "sum"),
            minimum=("minimum", "min"),
        )
        .round(3)
        .to_string(),
        flush=True,
    )


def publish(mixed, payload):
    # Ship the common scene once, without the unrelated 5E/5F trajectories.
    scene = previous.read_web(previous.LEGACY_WEB[mixed])
    for layout in scene["maps"]:
        for case in layout["cases"]:
            del case["runs"]
    scene["policies"] = [previous.POLICY, POLICY]
    payload["scene"] = scene
    WEB[mixed].write_text(
        "const deliveryData = " + json.dumps(payload, separators=(",", ":")) + ";\n",
        encoding="utf8",
    )


def generate(pilot=False):
    hp, env = calibrated(), inputs()[1]
    train, val = pd.read_csv(HISTORY), pd.read_csv(VALID)
    selected = int(ranking(val).index[0])
    assert len(train) == val.episode.max() == hp["episodes"]
    first = pd.read_csv(ROOT / "results/p5h_first.csv")
    legacy = pd.concat(
        [
            pd.read_csv(previous.RESULTS),
            pd.read_csv(previous.RECHECK),
            pd.read_csv(previous.STRESS),
            first[first.seed >= 93000],
        ]
    )
    controls = legacy[legacy.policy == previous.POLICY]
    seeds = sorted(map(int, controls.seed.unique()))
    fresh = list(range(hp["stress_start"], hp["stress_start"] + hp["stress_seeds"]))
    assert set(seeds).isdisjoint(fresh)
    assert set(seeds + fresh).isdisjoint(set(train.seed) | set(val.seed))

    def jobs(source, archive):
        return [
            (i, z, s, m, n, archive)
            for s in source
            for i in range(2)
            for z in env["fires"]
            for m in (False, True)
            for n in env["robot_counts"]
        ]

    runs, records = {False: {}, True: {}}, []
    with ProcessPoolExecutor(hp["workers"]) as pool:
        for data in pool.map(shift, jobs(seeds, True)):
            if "metrics" in data:
                row = data["metrics"]
                key = "/".join(str(row[k]) for k in ("width", "fire", "seed", "robots"))
                runs[row["mixed"]][key] = data
            else:
                row = data
            records.append(row)
            if len(records) % 80 == 0:
                print("Archived shifts", len(records), flush=True)
        main = pd.concat([controls, pd.DataFrame(records)], ignore_index=True).sort_values(KEY)
        summary(main)
        summary(main[main.seed < 82000])
        main.to_csv(RESULTS, index=False)
        if pilot:
            return
        pairs = []
        for pair in pool.map(shift, jobs(fresh, False)):
            pairs.extend(pair)
            if len(pairs) % 80 == 0:
                print("Fresh", len(pairs), flush=True)
        extra = pd.DataFrame(pairs).sort_values(KEY)
        extra.to_csv(STRESS, index=False)
        summary(extra)
    for mixed, data in runs.items():
        cols = KEY + [
            "total",
            "zero",
            "minimum",
            "idle",
            "burned",
            "fills",
            "delivered",
            "mana_used",
        ]
        payload = dict(
            policy=POLICY,
            runs=data,
            selected=selected,
            interval=hp["interval"],
            episodes=len(train),
            buffer=hp["buffer_ticks"],
            weight=hp["q_weight"],
            gate=hp["gate"],
            spread=hp["near_pace"],
            fireBuffer=hp["fire_buffer"],
            archive=main.loc[(main.mixed == mixed) & (main.seed >= 82000), cols].to_dict("records"),
            unseen=extra.loc[extra.mixed == mixed, cols].to_dict("records"),
        )
        publish(mixed, payload)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--pilot", action="store_true", help="Compare archived shifts only.")
    generate(parser.parse_args().pilot)
