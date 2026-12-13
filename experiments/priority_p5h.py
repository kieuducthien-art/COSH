"""Measure the impact of prioritizing distant clusters early on separate far-fire shifts."""

import json
from concurrent.futures import ProcessPoolExecutor
import pandas as pd

from experiments.train_p5h import (
    DeliveryVehicle,
    DeliveryDispatch,
    POLICY,
    Station,
    ROOT,
    make_case,
    rollout,
)
from experiments.tune_p5h import calibrated, nets, rank

OUTPUT = ROOT / "results/p5h_priority.csv"
WEIGHTS = ROOT / "configs/p5h_priority.json"
CANDIDATES = [(0, 0), (0.55, 0.15), (1.1, 0.25), (0.25, 0.5)]


def trial(job):
    i, s, m, n = job
    case = make_case(i, "far", s, m)
    rows = []
    for j, (early, combine) in enumerate(CANDIDATES):
        hp = {**calibrated(), "early": early, "combine": combine}
        agent = DeliveryDispatch(nets(), hp, Station(hp["rate"]))
        row, _ = rollout(case, "far", n, POLICY, agent, DeliveryVehicle)
        rows.append(dict(option=j, **row))
    return rows


def tune():
    jobs = [
        (i, s, m, n)
        for s in range(92500, 92508)
        for i in range(2)
        for m in (False, True)
        for n in (1, 3)
    ]
    rows = []
    with ProcessPoolExecutor(10) as pool:
        for group in pool.map(trial, jobs):
            rows.extend(group)
            if len(rows) % 64 == 0:
                print(len(rows), flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(OUTPUT, index=False)
    choices = {}
    for n, group in df.groupby("robots"):
        board = rank(group)
        print(n, board, flush=True)
        early, combine = CANDIDATES[board.index[0]]
        choices[str(n)] = dict(early=early, combine=combine)
    WEIGHTS.write_text(json.dumps(choices) + "\n", encoding="utf8")


if __name__ == "__main__":
    tune()
