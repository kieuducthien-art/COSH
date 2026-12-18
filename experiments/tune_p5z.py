"""Choose tradeoffs between additional stops and launching another vehicle."""

from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import pandas as pd
from experiments.controls_p5z import DEV
from experiments.train_p5z import HP, ROOT, parameters, run, make_case

TUNING = ROOT / "results/p5z_exploration.csv"


@lru_cache
def variants(m):
    base = parameters(m)
    compact = dict(
        base, radius=10, max_extra=13, follow_z=12, team_y=0.5, chain_z=7, return_z=9, fill_z=10
    )
    reach = dict(
        base,
        min_pick_y=0.27,
        min_fill_y=0.21,
        floor_x=0.25,
        enter_x=1,
        hold=7,
        radius=12,
        max_extra=18,
        shuttle_x=1.4,
        follow_z=12,
        return_z=9,
        fill_z=7,
        screen_x=False,
        deploy_t=False,
    )
    lean = dict(
        compact,
        min_pick_y=0.52,
        min_fill_y=0.39,
        hold=16,
        floor_x=0.56,
        enter_x=3,
        waste_y=9,
        shuttle_x=3.3,
        fill_z=8,
    )
    return [
        base,
        compact,
        reach,
        lean,
        dict(
            reach,
            priority_x=2,
            fill_z=2,
            chain_z=8,
            hold=4,
            shuttle_x=3.6,
            support_z=0.4,
            min_pick_y=0.36,
            min_fill_y=0.32,
            extra_x=0.15,
        ),
        dict(
            lean,
            min_pick_y=0.41,
            min_fill_y=0.35,
            fill_z=14,
            priority_x=14,
            shuttle_x=4,
            team_y=0.25,
            hold=10,
            follow_z=15,
            return_z=12,
            chain_z=2,
        ),
        dict(
            compact,
            min_pick_y=0.48,
            min_fill_y=0.38,
            hold=15,
            floor_x=0.49,
            enter_x=3,
            shuttle_x=3.8,
            fill_z=12,
            priority_x=11,
            reach_x=30,
            chain_z=2,
            return_z=12,
            follow_z=6,
            extra_x=0.43,
            support_z=0.5,
            team_y=0.25,
            waste_y=9,
        ),
        dict(
            reach,
            min_pick_y=0.36,
            min_fill_y=0.32,
            hold=9,
            floor_x=0.40,
            enter_x=3,
            shuttle_x=3.5,
            fill_z=10,
            priority_x=12,
            reach_x=23,
            chain_z=3,
            return_z=12,
            follow_z=15,
            extra_x=0.38,
            team_y=0.5,
            waste_y=8,
        ),
        dict(
            lean,
            min_pick_y=0.47,
            min_fill_y=0.4,
            hold=14,
            floor_x=0.51,
            shuttle_x=4,
            fill_z=9,
            priority_x=12,
            chain_z=2,
            return_z=10,
            follow_z=15,
            extra_x=0.28,
            team_y=0.25,
            support_z=0.5,
            radius=17,
            max_extra=24,
            reach_x=32,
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
