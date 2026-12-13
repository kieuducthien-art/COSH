"""Calibrate one-robot fill priorities using only initial scenario characteristics."""

from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache

import pandas as pd

from experiments.train_p5h import inputs
from experiments.train_p5i import ROOT, evaluate, make_case, settings
from experiments.tune_p5i import TABLE, rank

OUTPUT = ROOT / "results/p5i_solo.csv"


@lru_cache
def penalty():
    return float(rank(pd.read_csv(TABLE)).index[0])


def select(sample):
    """Prefer the default unless improvement exceeds one paired standard error."""
    losses = (sample.burned + sample.zero).groupby(sample.profile).sum()
    board = sample.assign(utility=sample.delivered + 4 * sample.fills).pivot(
        index="seed", columns="profile", values="utility"
    )
    safe = board.loc[:, losses == losses.min()]
    best = int(safe.mean().idxmax())
    if 0 in safe:
        delta = safe[best] - safe[0]
        if delta.mean() <= delta.sem():
            return 0
    return best


@lru_cache
def profiles():
    return {
        key: options[select(sample)]
        for key, sample in pd.read_csv(OUTPUT).groupby(["width", "fire"])
    }


options = [
    {},
    dict(pair_bonus=-0.22),
    dict(pair_bonus=-0.49),
    dict(pair_bonus=-0.35, combine=0.15, overhead=32),
]


def trial(job):
    i, z, s = job
    case = make_case(i, z, s, True)
    return [
        dict(
            profile=k,
            **evaluate(case, z, 1, {**settings(), "detour_penalty": penalty(), **option})[
                "metrics"
            ],
        )
        for k, option in enumerate(options)
    ]


if __name__ == "__main__":
    jobs = [
        (i, z, s) for s in range(103000, 103024) for i in range(2) for z in inputs()[1]["fires"]
    ]
    rows = []
    with ProcessPoolExecutor(6) as pool:
        for batch in pool.map(trial, jobs):
            rows.extend(batch)
    df = pd.DataFrame(rows)
    df.to_csv(OUTPUT, index=False)
    print(df.groupby("profile")[["delivered", "fills", "burned", "total"]].mean())
    print(df.groupby(["fire", "width", "profile"])[["delivered", "fills", "total"]].mean().round(3))
