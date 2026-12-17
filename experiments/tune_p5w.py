"""Select dispatch settings on the historical 5V cohort only."""

from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import pandas as pd
from experiments.train_p5w import ROOT, parameters, make_case, run
from experiments import run_p5v as prev

DEV = prev.HOLDOUT
TUNING = ROOT / "results/p5w_exploration.csv"


@lru_cache
def variants(m, protect_west=True):
    base = dict(parameters(m), protect_west=protect_west)
    return [
        base,
        dict(
            base,
            finish_w=13,
            pace_w=4.9,
            reserve_w=4,
            growth_w=9,
            solo_w=0.69,
            late_w=6,
            rate_w=1.3,
            finish_bonus=1.4,
            put_w=4,
            back_w=3,
            depart_v=40,
            fill_v=18,
            hold=7,
            wide_v=14,
        ),
        dict(
            base,
            finish_w=12,
            pace_w=4.8,
            reserve_w=6,
            growth_w=8,
            solo_w=0.88,
            late_w=10,
            rate_w=2.8,
            finish_bonus=3.8,
            put_w=6,
            back_w=3,
            price_v=0.67,
            value_v=5,
            extra_v=0.6,
            hold=10,
        ),
        dict(
            base,
            finish_w=13,
            pace_w=4.7,
            reserve_w=4,
            growth_w=9,
            solo_w=0.72,
            late_w=4,
            rate_w=1.6,
            finish_bonus=2.1,
            put_w=1,
            back_w=3,
            depart_v=45,
            fill_v=26,
            wide_v=14,
            restock_v=True,
            hold=7,
            urgency_w=3.2,
        ),
    ]


def trial(seed):
    c = make_case(seed)
    rows = []
    for m in (True, False):
        if not m:
            c.incoming = {}
        for i, h in enumerate(variants(m, False)):
            data, _ = run(c, h)
            rows.append({**data["metrics"], "policy": str(i)})
    return rows


if __name__ == "__main__":
    with ProcessPoolExecutor(4) as pool:
        rows = [row for group in pool.map(trial, DEV) for row in group]
    d = pd.DataFrame(rows)
    d.to_csv(TUNING, index=False)
    print(
        d.groupby(["mixed", "policy"]).agg(
            {
                "delivered": "mean",
                "fills": "sum",
                "empty_returns": "sum",
                "mana_used": "mean",
                "total": "mean",
                "burned": "sum",
                "zero": "sum",
                "minimum": "min",
            }
        )
    )
    print(d[d.burned > 0][["seed", "mixed", "policy"]])
