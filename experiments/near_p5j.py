"""Refine short putaways when a second or third robot can cover the pick."""

from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from itertools import product

import pandas as pd

from experiments.train_p5j import ROOT, evaluate, make_case, reference, settings
from experiments.tune_p5j import calibrated

TABLE = ROOT / "results/p5j_near.csv"
OPTIONS = [
    {},
    dict(gate=[4, 6, 8], peer_fill=0.48),
    dict(gate=[4, 6, 8], peer_fill=0.90, pair_bonus=0.5),
    dict(gate=[4, 6, 8], peer_fill=1.25, pair_bonus=0.58, detour_penalty=0),
    dict(gate=[4, 6, 8], peer_fill=1.5, pair_bonus=0.41, door_budget=4),
]


def trial(job):
    i, s = job
    case = make_case(i, "near", s, True)
    hp = calibrated(3, "near")
    rows = [dict(profile=-1, **reference(case, "near", 3)["metrics"])]
    for k, opt in enumerate(OPTIONS):
        rows.append(dict(profile=k, **evaluate(case, "near", 3, {**hp, **opt})["metrics"]))
    return rows


def rank(df):
    board = df.groupby("profile").agg(
        burned=("burned", "sum"),
        zero=("zero", "sum"),
        delivered=("delivered", "mean"),
        fills=("fills", "mean"),
    )
    board["losses"] = board.burned + board.zero
    d = board.delivered - board.loc[-1, "delivered"]
    f = board.fills - board.loc[-1, "fills"]
    # Target an extra 0.15 cartons per near-door shift, keeping deliveries.
    board["shortfall"] = (-d).clip(lower=0) + 20 * (0.15 - f).clip(lower=0)
    board["score"] = d + 10 * f
    return board.drop(-1).sort_values(
        ["losses", "shortfall", "score"], ascending=[True, True, False]
    )


@lru_cache
def settings_near():
    return {**calibrated(3, "near"), **OPTIONS[int(rank(pd.read_csv(TABLE)).index[0])]}


if __name__ == "__main__":
    with ProcessPoolExecutor(settings()["workers"]) as pool:
        records = [
            row
            for batch in pool.map(trial, product(range(2), range(113000, 113028)))
            for row in batch
        ]
    df = pd.DataFrame(records)
    df.to_csv(TABLE, index=False)
    print(rank(df))
    print(df.groupby(["width", "profile"])[["delivered", "fills", "burned", "zero"]].mean())
