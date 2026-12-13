"""Lock the deployment parameters on a disjoint set of 96 shifts."""

from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import json

import pandas as pd

from experiments.train_p5h import (
    DeliveryVehicle,
    DeliveryDispatch,
    DoubleDQN,
    POLICY,
    Station,
    ROOT,
    WEIGHTS,
    make_case,
    rollout,
    settings,
)

CALIBRATION = ROOT / "results/p5h_calibration.csv"
SELECTED = ROOT / "configs/p5h_selected.json"
OPTIONS = [
    {},
    dict(spread_ticks=6, fire_buffer=7, overhead=18, fill_credit=16),
    dict(spread_ticks=7, fire_buffer=8, overhead=35, fill_credit=15),
    dict(spread_ticks=7, fire_buffer=9, overhead=25, fill_credit=19, urgency=0.55),
]


@lru_cache
def calibrated():
    return {
        **settings(),
        **json.loads(SELECTED.read_text(encoding="utf8")),
        **json.loads((ROOT / "configs/p5h_safety.json").read_text(encoding="utf8")),
    }


@lru_cache
def nets():
    return {k: DoubleDQN.load(path) for k, path in WEIGHTS.items()}


def trial(job):
    i, z, s, m, n = job
    case = make_case(i, z, s, m)
    rows = []
    for j, params in enumerate(OPTIONS):
        hp = {**settings(), **params}
        agent = DeliveryDispatch(nets(), hp, Station(hp["rate"]))
        row, _ = rollout(case, z, n, POLICY, agent, DeliveryVehicle)
        rows.append(dict(option=j, **row))
    return rows


def rank(df):
    board = df.groupby("option").agg(
        zero=("zero", "sum"),
        burned=("burned", "sum"),
        delivery=("delivered", "mean"),
        total=("total", "mean"),
    )
    board["losses"] = board.burned + board.zero
    return board.sort_values(["losses", "delivery", "total"], ascending=[True, False, False])


def tune():
    jobs = [
        (i, z, s, m, n)
        for s in range(92000, 92006)
        for i in range(2)
        for z in ("far", "near")
        for m in (False, True)
        for n in (1, 3)
    ]
    rows = []
    with ProcessPoolExecutor(settings()["workers"]) as pool:
        for group in pool.map(trial, jobs):
            rows.extend(group)
            if len(rows) % 64 == 0:
                print(len(rows), flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(CALIBRATION, index=False)
    board = rank(df)
    print(board, flush=True)
    SELECTED.write_text(json.dumps(OPTIONS[board.index[0]]) + "\n", encoding="utf8")


if __name__ == "__main__":
    tune()
