"""Choose a solo putaway detour penalty on a disjoint calibration set."""

from concurrent.futures import ProcessPoolExecutor

import pandas as pd

from experiments.train_p5h import inputs
from experiments.train_p5i import ROOT, evaluate, make_case, settings

TABLE = ROOT / "results/p5i_calibration.csv"
PENALTIES = [0.0, 0.045, 0.085, 0.14]


def trial(job):
    i, z, s = job
    case = make_case(i, z, s, True)
    return [
        dict(penalty=p, **evaluate(case, z, 1, {**settings(), "detour_penalty": p})["metrics"])
        for p in PENALTIES
    ]


def rank(df):
    board = df.groupby("penalty").agg(
        burned=("burned", "sum"),
        zero=("zero", "sum"),
        delivered=("delivered", "mean"),
        fills=("fills", "mean"),
        total=("total", "mean"),
    )
    board["losses"] = board.burned + board.zero
    board["utility"] = board.delivered + 4 * board.fills
    return board.sort_values(["losses", "utility"], ascending=[True, False])


if __name__ == "__main__":
    jobs = [
        (i, z, s) for s in range(102000, 102024) for i in range(2) for z in inputs()[1]["fires"]
    ]
    rows = []
    with ProcessPoolExecutor(settings()["workers"]) as pool:
        for batch in pool.map(trial, jobs):
            rows.extend(batch)
            if len(rows) % 128 == 0:
                print(len(rows), rank(pd.DataFrame(rows)), flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(TABLE, index=False)
    print(df.groupby(["fire", "width", "penalty"])[["delivered", "fills", "total"]].mean().round(3))
