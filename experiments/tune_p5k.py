"""Jointly pick near and far dispatch settings on seeds excluded from testing."""

from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from itertools import product

import pandas as pd

from experiments.train_p5k import ROOT, evaluate, make_case, reference, settings

TABLE = ROOT / "results/p5k_calibration.csv"
PROFILES = range(3)


def options(n, z, m):
    if z == "near":
        if m:
            return [
                {},
                dict(
                    pair_bonus=0.85 if n == 1 else 1.3,
                    pairing=0.55,
                    detour_penalty=0,
                    peer_fill=1.8,
                    gate=[4, 6, 8],
                ),
                dict(
                    pair_bonus=1.4 if n == 1 else 2.4,
                    pairing=0.7,
                    detour_penalty=0,
                    peer_fill=2.0,
                    gate=[4, 5, 7],
                    extra_margin=3,
                ),
            ]
        return [{}, dict(gate=[4, 5, 8], overhead=50), dict(gate=[4, 6, 8], extra_margin=4)]
    return [
        {},
        dict(
            priority=0.55,
            pairing=0.22,
            overhead=32,
            early=0.7 if n == 3 else 0.35,
            pair_bonus=0.78 if n == 3 else 0.22,
        ),
        dict(
            priority=0.08,
            pairing=0.35,
            overhead=55,
            early=0.32,
            pair_bonus=0.8 if n == 3 else 0.24,
            buffer_ticks=12,
        ),
    ]


def trial(job):
    i, z, s, n, m = job
    case = make_case(i, z, s, m)
    rows = [dict(profile=-1, **reference(case, z, n)["metrics"])]
    for k, opt in enumerate(options(n, z, m)):
        rows.append(
            dict(profile=k, **evaluate(case, z, n, {**settings(n, z, m), **opt})["metrics"])
        )
    return rows


def rank(sample):
    means = sample.groupby(["fire", "profile"])[["delivered", "fills", "burned", "zero"]].mean()
    base = means.loc["near", -1] + means.loc["far", -1]
    rows = []
    for a, b in product(PROFILES, repeat=2):
        result = means.loc["near", a] + means.loc["far", b]
        d = result.delivered / base.delivered - 1
        f = result.fills / base.fills - 1 if base.fills else d
        rows.append(
            dict(
                near=a,
                far=b,
                losses=result.burned + result.zero,
                delivered=d,
                fills=f if base.fills else 0,
                worst=min(d, f),
                average=(d + f) / 2,
            )
        )
    return pd.DataFrame(rows).sort_values(
        ["losses", "worst", "average"], ascending=[True, False, False]
    )


@lru_cache
def calibrated(n, z, m):
    df = pd.read_csv(TABLE)
    best = rank(df[(df.robots == n) & (df.mixed == m)]).iloc[0]
    return {**settings(n, z, m), **options(n, z, m)[int(best[z])]}


if __name__ == "__main__":
    jobs = list(product(range(2), ("near", "far"), range(122000, 122012), (1, 3), (True, False)))
    records = []
    with ProcessPoolExecutor(settings()["workers"]) as pool:
        for rows in pool.map(trial, jobs):
            records.extend(rows)
            if len(records) % 192 == 0:
                print(len(records), flush=True)
    df = pd.DataFrame(records)
    df.to_csv(TABLE, index=False)
    print(
        df.groupby(["robots", "mixed", "fire", "profile"])[["delivered", "fills", "burned", "zero"]]
        .mean()
        .round(3)
    )
    for k, sample in df.groupby(["robots", "mixed"]):
        print(k, rank(sample).round(4).head(2))
