"""Pair 5K with archived 5J on identical shifts, then test both on new seeds."""

import argparse
import json
from concurrent.futures import ProcessPoolExecutor

import pandas as pd

from experiments import run_p5j as previous
from experiments.run_p5h import summary
from experiments.solo_p5k import TABLE as SOLO
from experiments.solo_p5k import tuned
from experiments.train_p5h import inputs
from experiments.train_p5k import (
    HISTORY,
    POLICY,
    ROOT,
    VALID,
    make_case,
    ranking,
    settings,
)
from experiments.train_p5k import (
    evaluate as simulate,
)
from experiments.tune_p5k import TABLE, calibrated

RESULTS = ROOT / "results/p5k_corridor.csv"
STRESS = ROOT / "results/p5k_unseen.csv"
WEB = {False: ROOT / "docs/corridor-pick.js", True: ROOT / "docs/corridor-mixed.js"}
KEY = previous.KEY


def parameters(case, zone, count):
    if count == 1 and zone == "far" and case.incoming:
        return tuned(case.layout.floor.grid.cols)
    return calibrated(count, zone, bool(case.incoming))


def evaluate(case, zone, count):
    hp = parameters(case, zone, count)
    run = simulate(case, zone, count, hp)
    run["reserve"] = hp["buffer_ticks"]
    return run


def shift(job):
    i, z, s, m, n, archive = job
    case = make_case(i, z, s, m)
    run = evaluate(case, z, n)
    if not archive:
        return [previous.evaluate(case, z, n)["metrics"], run["metrics"]]
    return run if s < 82000 else run["metrics"]


def publish(mixed, payload):
    WEB[mixed].write_text(
        "const corridorData = " + json.dumps(payload, separators=(",", ":")) + ";\n",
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
        set(train.seed) | set(val.seed) | set(pd.read_csv(TABLE).seed) | set(pd.read_csv(SOLO).seed)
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
        ordered = sorted(jobs(seeds, True), key=lambda j: (j[1] != "near", not j[3], -j[4]))
        for data in pool.map(shift, ordered):
            if "metrics" in data:
                row = data["metrics"]
                key = "/".join(str(row[k]) for k in ("width", "fire", "seed", "robots"))
                runs[row["mixed"]][key] = data
            else:
                row = data
            records.append(row)
            if row["burned"] or row["zero"]:
                print("Incident", row, flush=True)
            if len(records) % (2 * len(seeds)) == 0:
                part = pd.DataFrame(records[-2 * len(seeds) :])
                print(
                    part.groupby(["robots", "mixed", "fire"])[
                        ["delivered", "fills", "minimum", "burned", "zero"]
                    ].mean(),
                    flush=True,
                )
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
    dashboard = pd.concat([main, extra])
    five = []
    for (n, m, p), group in dashboard.groupby(["robots", "mixed", "policy"]):
        if not m and n != 3:
            continue
        five.append(
            dict(
                robots=int(n),
                mixed=bool(m),
                policy=p,
                count=len(group),
                delivered=float(group.delivered.mean()),
                fills=float(group.fills.mean()),
            )
        )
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
            objectives=five,
            runs=data,
            selected=selected,
            interval=hp["interval"],
            episodes=len(train),
            reserves={
                str(n): {z: calibrated(n, z, mixed)["buffer_ticks"] for z in env["fires"]}
                for n in (1, 3)
            },
            weight=hp["q_weight"],
            gate=hp["gate"],
            doorBudget=hp["door_budget"],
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
