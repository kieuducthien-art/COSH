"""Calibrate the single-vehicle delivery tradeoff without changing the test set."""

from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from itertools import product

import pandas as pd

from experiments.train_p5k import ROOT, evaluate, make_case, reference
from experiments.tune_p5k import calibrated

TABLE = ROOT / "results/p5k_solo.csv"
OPTIONS = [
    {},
    dict(pairing=0.04, pair_bonus=0.04, overhead=42, priority=0.18, buffer_ticks=12),
    dict(
        pairing=0.02,
        pair_bonus=-0.04,
        overhead=32,
        priority=0.2,
        buffer_ticks=10,
        basket_weight=0.2,
    ),
    dict(
        pairing=0.08,
        pair_bonus=0.14,
        overhead=32,
        priority=0.02,
        buffer_ticks=12,
        basket_weight=0.30,
        combine=0.12,
    ),
    dict(
        pairing=0.03,
        pair_bonus=0.08,
        overhead=45,
        priority=0.35,
        buffer_ticks=12,
        detour_penalty=0.12,
    ),
]


def trial(job):
    i, s = job
    case = make_case(i, "far", s, True)
    baseline = calibrated(1, "far", True)
    rows = [dict(profile=-1, **reference(case, "far", 1)["metrics"])]
    for k, option in enumerate(OPTIONS):
        rows.append(dict(profile=k, **evaluate(case, "far", 1, {**baseline, **option})["metrics"]))
    return rows


def rank(df):
    """Choose one profile per layout with a shared floor on putaways."""
    by_width = df.groupby(["width", "profile"])[["burned", "zero", "delivered", "fills"]].mean()
    base = by_width.loc[60, -1] + by_width.loc[120, -1]
    rows = []
    for small, large in product(range(len(OPTIONS)), repeat=2):
        result = by_width.loc[60, small] + by_width.loc[120, large]
        rows.append(
            dict(
                small=small,
                large=large,
                losses=result.burned + result.zero,
                shortfall=max(0.0, round(base.fills - result.fills, 10)),
                delivered=result.delivered / 2,
                fills=result.fills / 2,
            )
        )
    return pd.DataFrame(rows).sort_values(
        ["losses", "shortfall", "delivered", "fills"], ascending=[True, True, False, False]
    )


@lru_cache
def tuned(width):
    winner = rank(pd.read_csv(TABLE)).iloc[0]
    return {
        **calibrated(1, "far", True),
        **OPTIONS[int(winner["small" if width == 60 else "large"])],
    }


if __name__ == "__main__":
    with ProcessPoolExecutor(7) as pool:
        batches = pool.map(trial, product(range(2), range(123000, 123024)))
        df = pd.DataFrame(row for batch in batches for row in batch)
    df.to_csv(TABLE, index=False)
    print(rank(df))
    print(df.groupby(["width", "profile"])[["delivered", "fills", "total"]].mean())
