"""Tune net bid weights, inventory and launch profiles on development shifts."""

from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import pandas as pd
from experiments.controls_p5ab import DEV
from experiments.train_p5ab import HP, ROOT, run, make_case

TUNING = ROOT / "results/p5ab_exploration.csv"


@lru_cache
def variants(m):
    from experiments.tune_p5aa import variants as previous

    def config(profile, **overrides):
        base = previous(m)[profile]
        return {
            **base,
            **{k: v for k, v in HP.items() if not k.endswith("_aa")},
            "relay_aa": 0,
            **overrides,
        }

    return [
        config(3),
        config(2, cost_ab=0.38, risk_ab=6, weight_ab=1.2),
        config(8, weight_ab=0.55, cost_ab=0.32, risk_ab=6),
        config(5, hold=10, weight_ab=1.5, launch_aa=1.05),
        config(7, cost_ab=0.2, weight_ab=0.55, min_fill_y=0.31, hold=9),
        config(6, cost_ab=0.33, weight_ab=1.25, risk_ab=6, hold=10),
        config(
            3,
            cost_ab=0.32,
            risk_ab=6,
            weight_ab=1.1,
            launch_aa=0.85,
            paired_aa=2,
            min_pick_y=0.48,
            min_fill_y=0.38,
            rate_aa=3,
            hold=12,
        ),
        config(
            3,
            weight_ab=0.4,
            fill_z=10,
            min_pick_y=0.40,
            min_fill_y=0.31,
            shuttle_x=2.5,
            priority_x=11,
            reach_x=36,
            extra_x=0.23,
            hold=8,
        ),
        config(
            3,
            witness_x=False,
            crosscheck_x=True,
            hold=8,
            min_pick_y=0.4,
            min_fill_y=0.32,
            floor_x=0.38,
            reach_x=32,
            shuttle_x=2.3,
        ),
        config(
            8,
            witness_x=False,
            crosscheck_x=True,
            hold=12,
            fire_buffer=3,
            min_pick_y=0.5,
            min_fill_y=0.38,
            extra_x=0.3,
            launch_aa=1.1,
        ),
        config(
            7,
            enter_x=1,
            min_pick_y=0.21,
            min_fill_y=0.22,
            floor_x=0.28,
            rate_aa=4,
            priority_x=14,
            shuttle_x=2,
            reach_x=36,
            hold=5,
            launch_aa=0.25,
        ),
        config(
            3,
            wide_v=50,
            min_pick_y=0.52,
            min_fill_y=0.41,
            hold=14,
            floor_x=0.57,
            extra_x=0.42,
            launch_aa=1.2,
            rate_aa=6,
            weight_ab=1.6,
        ),
    ]


def trial(job):
    seed, first = job
    c = make_case(seed)
    rows = []
    for m in (True, False):
        if not m:
            c.incoming = {}
        for k, hp in enumerate(variants(m)):
            if k < first:
                continue
            result = run(c, hp)[0]
            rows.append(dict(result["metrics"], policy=k, handoffs=len(result["transfers"])))
    return rows


if __name__ == "__main__":
    import sys

    first = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    with ProcessPoolExecutor(HP["workers"]) as pool:
        rows = []
        for i, batch in enumerate(pool.map(trial, [(seed, first) for seed in DEV]), 1):
            rows.extend(batch)
            if i % 20 == 0:
                print(i, flush=True)
    data = pd.DataFrame(rows)
    if first:
        before = pd.read_csv(TUNING)
        data = pd.concat([before[before.policy < first], data], ignore_index=True)
    data.to_csv(TUNING, index=False)
    print(
        data.groupby(["mixed", "policy"])[
            ["burned", "zero", "delivered", "fills", "empty_returns", "mana_used", "total", "close"]
        ]
        .sum()
        .to_string()
    )
    print(data[data.burned > 0][["seed", "policy", "mixed"]])
