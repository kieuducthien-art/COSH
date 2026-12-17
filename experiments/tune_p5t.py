"""Compare routes only on historical 5S seeds."""

from concurrent.futures import ProcessPoolExecutor
import pandas as pd
from experiments.train_p5t import ROOT, parameters, make_case, run
from experiments.baseline_p5p import stats
from experiments import run_p5s as prev

DEV = prev.HOLDOUT
RISK = tuple(dict.fromkeys((*prev.RISK, 260130, 260167, 260009, 260069, 260186, 290075)))
TUNING = ROOT / "results/p5t_calibration.csv"


def variants(m):
    return [
        {**parameters(m), "deploy_t": True, **v}
        for v in [
            dict(
                launch_cost=0.55,
                late=10,
                pace_t=7,
                reach_t=26,
                depart=6,
                value_t=0.5,
                fill_first=4,
                fire_buffer=2,
                efficiency=0.4,
                fill_window=19,
                short=3,
                min_t=True,
                edge_t=4,
                select_t=0.6,
                hold=9,
                gain_t=0.45,
                safe_t=0.4,
            ),
            dict(
                launch_cost=0.55,
                late=9,
                pace_t=7,
                reach_t=28,
                depart=6,
                value_t=1.2,
                fill_first=8,
                fire_buffer=2,
                efficiency=0.44,
                fill_window=21,
                short=4,
                min_t=True,
                edge_t=4,
                select_t=0.55,
                hold=10,
                gain_t=0.6,
                safe_t=0.4,
                resupply=22,
                finish_fill=True,
                return_t=6,
            ),
            dict(
                launch_cost=0.54,
                late=9,
                pace_t=7,
                reach_t=27,
                depart=6,
                value_t=1.4,
                fill_first=7,
                fire_buffer=2,
                efficiency=0.42,
                fill_window=20,
                short=3.5,
                min_t=True,
                edge_t=3.8,
                select_t=0.55,
                hold=9,
                gain_t=0.75,
                safe_t=0.4,
                resupply=28,
                finish_fill=True,
                return_t=6,
            ),
        ]
    ]


def trial(seed):
    c = make_case(seed)
    rows = []
    for m in [True, False]:
        if not m:
            c.incoming = {}
        for i, h in enumerate(variants(m)):
            data, _ = run(c, h)
            rows.append({**data["metrics"], "policy": i})
    return rows


if __name__ == "__main__":
    with ProcessPoolExecutor(10) as pool:
        rows = []
        for group in pool.map(trial, [*RISK, *DEV]):
            rows.extend(group)
            if len(rows) % 120 == 0:
                print(len(rows), flush=True)
    d = pd.DataFrame(rows)
    d.to_csv(TUNING, index=False)
    c = pd.read_csv(prev.CHECK)
    g = pd.concat([d[d.seed.isin(DEV)], c])
    print(stats(g).to_string())
    print(g.groupby(["mixed", "policy"])[["empty_returns", "multi", "paired", "returns"]].sum())
    print(d[d.burned > 0][["seed", "mixed", "policy"]].to_string(index=False))
