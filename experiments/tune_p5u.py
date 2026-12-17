"""Select dispatch settings on the historical 5T cohort only."""

from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import pandas as pd
from experiments.train_p5u import ROOT, parameters, make_case, run
from experiments.baseline_p5p import stats
from experiments import run_p5t as prev

DEV = prev.HOLDOUT
TUNING = ROOT / "results/p5u_calibration.csv"


@lru_cache
def variants(m):
    return [
        {**parameters(m), **v}
        for v in [
            dict(
                service_u=9,
                last_u=6,
                front_u=3.15,
                pace_u=5.4,
                rate_u=1.2,
                risk_u=1.3,
                pair_u=0.5,
                cross_u=5.5,
                hold=5,
                fill_window=22,
                select_t=0.55,
                launch_cost=0.5,
                efficiency=0.36,
                follow=0.5,
                fire_buffer=2,
                depart=7,
                late=7,
                value_t=3,
                fill_first=11,
                reach_t=30,
                min_t=True,
                short=4,
            ),
            dict(
                service_u=12,
                last_u=5,
                front_u=2.9,
                pace_u=6.2,
                rate_u=1.0,
                risk_u=1.8,
                pair_u=0.8,
                finish_u=13,
                cross_u=5.5,
                hold=4,
                return_t=10,
                fill_window=22,
                select_t=0.56,
                launch_cost=0.48,
                efficiency=0.3,
                follow=1.3,
                min_t=True,
                fire_buffer=2,
                depart=7,
                late=6,
                value_t=4,
                fill_first=10,
                reach_t=30,
            ),
            dict(
                service_u=10,
                last_u=7,
                front_u=3.5,
                pace_u=5.9,
                rate_u=2.5,
                risk_u=1,
                pair_u=0.8,
                finish_u=15,
                cross_u=5.6,
                hold=6,
                return_t=8,
                fill_window=22,
                select_t=0.59,
                launch_cost=0.54,
                efficiency=0.52,
                follow=0.4,
                fire_buffer=2,
                late=9,
                value_t=3,
                fill_first=13,
                reach_t=28,
                short=5,
                edge_t=4.4,
            ),
        ]
    ]


def trial(seed):
    c = make_case(seed)
    rows = []
    for m in (True, False):
        if not m:
            c.incoming = {}
        for i, h in enumerate(variants(m)):
            data, _ = run(c, h)
            rows.append({**data["metrics"], "policy": str(i)})
    return rows


if __name__ == "__main__":
    with ProcessPoolExecutor(3) as pool:
        rows = []
        for group in pool.map(trial, DEV):
            rows.extend(group)
            if len(rows) % 120 == 0:
                print(len(rows), flush=True)
    d = pd.DataFrame(rows)
    d.to_csv(TUNING, index=False)
    g = pd.concat([d, pd.read_csv(prev.CHECK)])
    print(stats(g).to_string())
    print(g.groupby(["mixed", "policy"])[["empty_returns", "multi", "paired", "returns"]].sum())
    print(d[d.burned > 0][["seed", "mixed", "policy"]].to_string(index=False))
