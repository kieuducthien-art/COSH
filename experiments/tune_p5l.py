"""Select a profile for each fleet and workload using paired calibration shifts."""

from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from itertools import product

import pandas as pd

from experiments.train_p5l import ROOT, settings, make_case, previous, evaluate

TABLE = ROOT / "results/p5l_calibration.csv"


def options(n, z, m):
    if z == "near":
        return [
            {},
            dict(near_pace=7, door_budget=7, gate=[4, 5, 7], match=0.15, extra_margin=3),
            dict(
                near_pace=7,
                door_budget=7,
                gate=[4, 6, 8],
                match=0.42,
                overhead=24,
                extra_margin=2,
                q_weight=0.32,
            ),
        ]
    return [
        {},
        dict(
            match=0.32,
            advance=0.6,
            skip=0.15,
            density=0,
            priority=0.3 if n == 3 else 0.15,
            overhead=48,
        ),
        dict(
            match=0.12,
            advance=1,
            skip=0.5,
            density=0.12,
            q_weight=0.34,
            overhead=60 if n == 3 else 35,
            early=0.58 if n == 3 else 0.4,
            pair_bonus=0.4 if n == 3 else 0.1,
        ),
    ]


def trial(job):
    i, z, s = job
    rows = []
    case = make_case(i, z, s, True)
    cartons = case.incoming
    for n, m in product((1, 3), (False, True)):
        case.incoming = cartons if m else {}
        base = settings(n, z, m, 60 * (1 + i))
        rows.append(dict(profile=-1, **previous.evaluate(case, z, n)["metrics"]))
        for k, opt in enumerate(options(n, z, m)):
            run = evaluate(case, z, n, {**base, **opt})
            rows.append(dict(profile=k, **run["metrics"]))
    return rows


def rank(sample):
    means = sample.groupby(["fire", "profile"])[["delivered", "fills", "burned", "zero"]].mean()
    floor = sample.groupby(["fire", "profile"]).minimum.min()
    base = means.loc["near", -1] + means.loc["far", -1]
    solo = sample.robots.iloc[0] == 1
    rows = []
    for a, b in product(range(3), repeat=2):
        result = means.loc["near", a] + means.loc["far", b]
        energy = min(floor.loc["near", a], floor.loc["far", b])
        d = result.delivered / base.delivered - 1
        f = result.fills / base.fills - 1 if base.fills else 0
        rows.append(
            dict(
                near=a,
                far=b,
                losses=result.burned + result.zero,
                deficit=max(0, 15 - energy),
                delivered=d,
                fills=f,
                score=d + (0.3 * min(0.06, f) if solo else 0.15 * min(f, 0)),
            )
        )
    return pd.DataFrame(rows).sort_values(
        ["losses", "deficit", "score"], ascending=[True, True, False]
    )


@lru_cache
def selected(n, m):
    df = pd.read_csv(TABLE)
    winner = rank(df[(df.robots == n) & (df.mixed == m)]).iloc[0]
    return {z: int(winner[z]) for z in ("near", "far")}


def parameters(case, z, n):
    m = bool(case.incoming)
    hp = settings(n, z, m, case.layout.floor.grid.cols)
    return {**hp, **options(n, z, m)[selected(n, m)[z]]}


if __name__ == "__main__":
    jobs = product(range(2), ("near", "far"), range(132000, 132012))
    records = []
    with ProcessPoolExecutor(settings()["workers"]) as pool:
        for rows in pool.map(trial, jobs):
            records.extend(rows)
            if len(records) % 128 == 0:
                print("Calibration", len(records), flush=True)
    df = pd.DataFrame(records)
    df.to_csv(TABLE, index=False)
    for k, sample in df.groupby(["robots", "mixed"]):
        print(k, rank(sample).head(2))
