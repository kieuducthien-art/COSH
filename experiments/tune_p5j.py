"""Choose zone-specific bidding weights jointly for both metrics per fleet size."""

from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from itertools import product

import pandas as pd

from experiments.train_p5j import ROOT, evaluate, make_case, reference, settings

TABLE = ROOT / "results/p5j_calibration.csv"


def candidates(n, z):
    if z == "near":
        return [
            {},
            dict(
                pair_bonus=0.52, detour_penalty=0, balance=0.18, basket_weight=0.15, gate=[4, 6, 8]
            ),
            dict(
                pair_bonus=0.32,
                detour_penalty=0.015,
                balance=0.36,
                basket_weight=0.44,
                gate=[4, 6, 9],
                overhead=40,
            ),
        ]
    return [
        {},
        dict(
            pair_bonus=0.06 if n == 1 else 0.42,
            detour_penalty=0.09 if n == 1 else 0,
            overhead=42,
            combine=0,
            basket_weight=0.36,
            road_cost=0.55,
        ),
        dict(
            pair_bonus=0.05 if n == 1 else 0.45,
            detour_penalty=0.05 if n == 1 else 0,
            overhead=20,
            combine=0.24,
            basket_weight=0.08,
            balance=0.30,
            early=0.4,
        ),
    ]


def trial(job):
    i, z, s, n = job
    case = make_case(i, z, s, True)
    rows = [dict(profile=-1, **reference(case, z, n)["metrics"])]
    for k, option in enumerate(candidates(n, z)):
        data = evaluate(case, z, n, {**settings(n), **option})
        rows.append(dict(profile=k, **data["metrics"]))
    return rows


def ranks(sample):
    means = sample.groupby(["fire", "profile"])[["delivered", "fills", "burned", "zero"]].mean()
    base = means.loc["near", -1] + means.loc["far", -1]
    rows = []
    for a, b in product(range(3), repeat=2):
        result = means.loc["near", a] + means.loc["far", b]
        d, f = result.delivered / base.delivered - 1, result.fills / base.fills - 1
        rows.append(
            dict(
                near=a,
                far=b,
                losses=result.burned + result.zero,
                delivered=d,
                fills=f,
                worst=min(d, f),
                average=(d + f) / 2,
            )
        )
    return pd.DataFrame(rows).sort_values(
        ["losses", "worst", "average"], ascending=[True, False, False]
    )


@lru_cache
def calibrated(n, z):
    table = pd.read_csv(TABLE)
    winner = ranks(table[table.robots == n]).iloc[0]
    return {**settings(n), **candidates(n, z)[int(winner[z])]}


if __name__ == "__main__":
    jobs = list(product(range(2), ("near", "far"), range(112000, 112012), (1, 3)))
    records = []
    with ProcessPoolExecutor(settings()["workers"]) as pool:
        for rows in pool.map(trial, jobs):
            records.extend(rows)
            if len(records) % 96 == 0:
                print(len(records), flush=True)
    df = pd.DataFrame(records)
    df.to_csv(TABLE, index=False)
    print(
        df.groupby(["robots", "fire", "profile"])[["delivered", "fills", "burned", "zero"]]
        .mean()
        .round(3)
    )
    for n, sample in df.groupby("robots"):
        print(n, ranks(sample).round(4).head(3))
