"""Choose tradeoffs between additional stops and launching another vehicle."""

from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import pandas as pd
from experiments.controls_p5y import DEV
from experiments.train_p5y import HP, ROOT, parameters, run, make_case

TUNING = ROOT / "results/p5y_exploration.csv"


@lru_cache
def variants(m):
    base = parameters(m)
    quick = dict(
        base,
        min_pick_y=0.68,
        min_fill_y=0.6,
        weight_y=4,
        team_y=2,
        waste_y=9,
        shuttle_x=3,
        floor_x=0.61,
        hold=15,
        restock_y=6,
        extra_x=0.56,
        priority_x=1,
    )
    rich = dict(
        base,
        min_pick_y=0.56,
        min_fill_y=0.42,
        floor_x=0.43,
        reach_x=42,
        enter_x=3,
        extra_x=0.3,
        team_y=2,
        weight_y=4,
        priority_x=6,
        shuttle_x=1.6,
        pace_v=7.9,
        rate_v=1,
    )
    more = dict(
        rich,
        min_fill_y=0.31,
        min_pick_y=0.45,
        priority_x=3,
        shuttle_x=2.4,
        enter_x=3,
        hold=12,
        restock_y=3,
        fill_v=48,
        overlap_y=4,
    )
    return [
        base,
        quick,
        rich,
        dict(
            quick,
            shuttle_x=2,
            priority_x=5,
            min_pick_y=0.59,
            min_fill_y=0.54,
            reach_x=40,
            enter_x=4,
            extra_x=0.38,
            weight_y=3,
            team_y=1,
            restock_y=1.5,
        ),
        dict(
            rich,
            priority_x=2.5,
            min_pick_y=0.67,
            min_fill_y=0.58,
            shuttle_x=2.7,
            extra_x=0.5,
            rate_v=2,
            hold=17,
            overlap_y=4,
            restock_y=5,
            waste_y=10,
        ),
        more,
        dict(
            more,
            min_pick_y=0.34,
            min_fill_y=0.28,
            shuttle_x=3.4,
            extra_x=0.42,
            priority_x=6,
            rate_v=2,
        ),
        dict(
            more,
            team_y=2.4,
            weight_y=2.5,
            priority_x=10,
            shuttle_x=1.8,
            min_pick_y=0.41,
            min_fill_y=0.25,
            extra_x=0.41,
            hold=14,
        ),
        dict(
            more,
            team_y=0.75,
            weight_y=3,
            priority_x=1,
            shuttle_x=3,
            min_fill_y=0.39,
            extra_x=0.47,
            hold=15,
            floor_x=0.58,
            waste_y=7,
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
            rows.append(dict(result["metrics"], policy=k))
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
