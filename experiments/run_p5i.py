"""Pair 5I with archived 5H on identical shifts, then test both on new seeds."""

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache

import pandas as pd

from experiments import run_p5h as previous
from experiments.solo_p5i import OUTPUT, penalty, profiles
from experiments.train_p5h import inputs
from experiments.train_p5i import (
    HISTORY,
    POLICY,
    ROOT,
    VALID,
    make_case,
    ranking,
    settings,
)
from experiments.train_p5i import (
    evaluate as simulate,
)
from experiments.tune_p5i import TABLE

RESULTS = ROOT / "results/p5i_paired.csv"
STRESS = ROOT / "results/p5i_unseen.csv"
WEB = {False: ROOT / "docs/paired-pick.js", True: ROOT / "docs/paired-mixed.js"}
KEY = previous.KEY


@lru_cache
def deployed(count):
    if count == 1:
        return {**settings(count), "detour_penalty": penalty()}
    return settings(count)


def evaluate(case, zone, count):
    hp = deployed(count)
    if count == 1 and case.incoming:
        hp = {**hp, **profiles()[case.layout.floor.grid.cols, zone]}
    return simulate(case, zone, count, hp)


def shift(job):
    i, z, s, m, n, archive = job
    case = make_case(i, z, s, m)
    run = evaluate(case, z, n)
    if not archive:
        return [previous.evaluate(case, z, n)["metrics"], run["metrics"]]
    return run if s < 82000 else run["metrics"]


def publish(mixed, payload):
    WEB[mixed].write_text(
        "const pairedData = " + json.dumps(payload, separators=(",", ":")) + ";\n",
        encoding="utf8",
    )


def generate(pilot=False):
    hp, env = settings(), inputs()[1]
    train, val = pd.read_csv(HISTORY), pd.read_csv(VALID)
    selected = int(ranking(val).index[0])
    assert len(train) == val.episode.max() == hp["episodes"]
    legacy = pd.concat([pd.read_csv(previous.RESULTS), pd.read_csv(previous.STRESS)])
    controls = legacy[legacy.policy == previous.POLICY]
    seeds = sorted(map(int, controls.seed.unique()))
    fresh = list(range(hp["stress_start"], hp["stress_start"] + hp["stress_seeds"]))
    assert set(seeds).isdisjoint(fresh)
    assert set(seeds + fresh).isdisjoint(
        set(train.seed)
        | set(val.seed)
        | set(pd.read_csv(TABLE).seed)
        | set(pd.read_csv(OUTPUT).seed)
    )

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
        previous.summary(main)
        previous.summary(main[main.seed < 82000])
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
        previous.summary(extra)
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
            detour=deployed(1)["detour_penalty"],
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
