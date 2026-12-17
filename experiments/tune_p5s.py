"""Use historical cases only. Each profile sees the same fire, orders and people."""

from concurrent.futures import ProcessPoolExecutor
import pandas as pd
from experiments.train_p5s import ROOT, parameters, make_case, run
from experiments.baseline_p5p import stats
from experiments import run_p5r as prev

DEV = range(240000, 240100)
RISK = (*prev.RISK, 240125, 220018, 251003)
TUNING = ROOT / "results/p5s_calibration.csv"


def variants(m):
    return [
        {**parameters(m), "guard_s": True, "close_stop": 7, **settings}
        for settings in [
            dict(
                bundle=0.55,
                follow=2.5,
                hold=8,
                finish_s=7,
                pair_s=0.4,
                short=3,
                fill_first=3,
                resupply=32,
                witness=6,
                depart=6.2,
                launch_cost=0.52,
                fill_window=19,
                late=8,
                coast=8,
            ),
            dict(
                bundle=1.2,
                follow=2.5,
                hold=8,
                finish_s=7,
                pair_s=0.45,
                short=2,
                fill_first=3.5,
                resupply=30,
                witness=6,
                depart=6.5,
                launch_cost=0.52,
                fill_window=20,
                late=12,
                coast=10,
                near_pace=8,
                open_pace=8,
                window_pace=8,
                fire_buffer=2,
            ),
            dict(
                bundle=0.45,
                follow=2,
                hold=10,
                finish_s=7,
                pair_s=0.3,
                short=2,
                fill_first=3,
                resupply=36,
                witness=6,
                depart=6,
                launch_cost=0.55,
                fill_window=16,
                late=10,
                coast=9,
                fire_buffer=2,
                minimum_slack=5,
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
        for group in pool.map(trial, [*DEV, *RISK]):
            rows.extend(group)
            if len(rows) % 120 == 0:
                print(len(rows), flush=True)
    d = pd.DataFrame(rows)
    d.to_csv(TUNING, index=False)
    c = pd.read_csv(prev.CHECK)
    print(stats(pd.concat([d[d.seed.isin(DEV)], c[c.seed.isin(DEV)]])).to_string())
    print(
        d[d.seed.isin(DEV)]
        .groupby(["mixed", "policy"])[["empty_returns", "multi", "paired", "returns"]]
        .sum()
    )
    print(d[d.burned > 0][["seed", "mixed", "policy"]].to_string(index=False))
