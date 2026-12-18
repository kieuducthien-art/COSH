"""Choose tradeoffs between additional stops and launching another vehicle."""

from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import pandas as pd
from experiments.controls_p5aa import DEV
from experiments.train_p5aa import HP, ROOT, parameters, run, make_case

TUNING = ROOT / "results/p5aa_exploration.csv"


@lru_cache
def variants(m):
    base = parameters(m)
    rich = dict(
        base,
        hold=3,
        min_pick_y=0.30,
        min_fill_y=0.28,
        enter_x=2,
        extra_x=0.18,
        floor_x=0.32,
        fill_z=9,
        shuttle_x=2.0,
        return_z=9,
        priority_x=9,
        screen_x=False,
    )
    lean = dict(
        base,
        hold=13,
        min_pick_y=0.51,
        min_fill_y=0.4,
        enter_x=3,
        floor_x=0.52,
        shuttle_x=3.7,
        launch_aa=0.9,
        rate_aa=7,
        relay_aa=9,
        reach_x=30,
    )
    return [
        base,
        rich,
        lean,
        dict(
            base,
            hold=10,
            extra_x=0.32,
            min_fill_y=0.35,
            launch_aa=0.65,
            chain_z=3,
            follow_z=7,
            shuttle_x=3.4,
            rate_aa=2,
            prefix_aa=4,
            paired_aa=1,
            relay_aa=24,
        ),
        dict(
            lean,
            min_pick_y=0.46,
            min_fill_y=0.34,
            reach_x=40,
            priority_x=10,
            shuttle_x=2.1,
            hold=9,
            follow_z=6,
            prefix_aa=4,
            rate_aa=1,
            paired_aa=3,
            relay_aa=10,
            extra_x=0.25,
        ),
        dict(
            rich,
            relay_aa=22,
            launch_aa=1,
            min_pick_y=0.40,
            shuttle_x=3.4,
            hold=8,
            extra_x=0.23,
            min_fill_y=0.36,
            priority_x=13,
            paired_aa=1,
            reach_x=29,
            rate_aa=2,
            prefix_aa=4,
        ),
        dict(
            rich,
            wide_v=50,
            hold=8,
            min_pick_y=0.4,
            shuttle_x=3.2,
            launch_aa=0.9,
            min_fill_y=0.34,
            return_z=12,
            priority_x=12,
            rate_aa=1,
            prefix_aa=3,
            paired_aa=2,
        ),
        dict(
            lean,
            wide_v=50,
            hold=6,
            min_pick_y=0.42,
            min_fill_y=0.34,
            priority_x=6,
            reach_x=40,
            shuttle_x=3.0,
            extra_x=0.28,
            launch_aa=0.4,
            rate_aa=2,
            prefix_aa=2,
            follow_z=6,
        ),
        dict(
            base,
            hold=10,
            priority_x=8,
            launch_aa=0.6,
            extra_x=0.35,
            min_pick_y=0.45,
            min_fill_y=0.4,
            shuttle_x=3.5,
            relay_aa=10,
            prefix_aa=2,
            rate_aa=1,
            paired_aa=1,
            fill_z=8,
            return_z=8,
            team_y=1.5,
            support_z=0.6,
            reach_x=36,
            chain_z=2,
            follow_z=5,
        ),
        dict(
            base,
            hold=11,
            min_pick_y=0.48,
            min_fill_y=0.41,
            priority_x=9,
            extra_x=0.32,
            shuttle_x=2.3,
            reach_x=34,
            radius=18,
            max_extra=32,
            launch_aa=0.9,
            fill_z=6,
            rate_aa=2,
            paired_aa=1,
            prefix_aa=4,
            team_y=1,
            follow_z=4,
            relay_aa=5,
            screen_x=True,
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
