"""Select acceptance and chaining settings on previously published 5W seeds."""

from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import pandas as pd

from experiments.train_p5x import HP, ROOT, make_case, parameters, run
from experiments.controls_p5x import DEV

TUNING = ROOT / "results/p5x_exploration.csv"


@lru_cache
def variants(m):
    base = parameters(m)
    efficient = dict(
        base, floor_x=0.67, enter_x=7, benefit_x=3.4, waste_x=6, hold=12, extra_x=0.49, depart_x=27
    )
    shuttle = dict(
        base,
        local_x=17,
        hold=12,
        reach_x=37,
        screen_x=True,
        fill_v=40,
        put_w=7,
        depart_x=60,
        shuttle_x=2,
        extra_x=0.44,
        enter_x=6,
        floor_x=0.61,
    )
    return [
        base,
        efficient,
        dict(efficient, reach_x=29, enter_x=10, floor_x=0.82, fill_v=32, put_w=6),
        dict(
            base,
            hold=12,
            enter_x=6,
            floor_x=0.58,
            extra_x=0.36,
            reach_x=39,
            pace_v=8.2,
            fill_v=35,
            put_w=6,
            rate_v=1,
        ),
        dict(
            base,
            screen_x=True,
            hold=12,
            enter_x=6,
            floor_x=0.58,
            extra_x=0.44,
            reach_x=38,
            fill_v=38,
            put_w=8,
            shuttle_x=1.5,
            depart_x=55,
        ),
        dict(efficient, screen_x=True, reach_x=36, fill_v=36, put_w=10, shuttle_x=2.5, depart_x=58),
        dict(
            base,
            screen_x=True,
            hold=15,
            enter_x=5,
            floor_x=0.54,
            extra_x=0.4,
            reach_x=40,
            pace_v=8.1,
            fill_v=40,
            put_w=6,
            shuttle_x=1,
            depart_x=50,
        ),
        dict(
            efficient,
            screen_x=True,
            hold=14,
            enter_x=5,
            floor_x=0.61,
            extra_x=0.55,
            fill_v=45,
            put_w=6,
            shuttle_x=1.75,
            depart_x=50,
            rate_v=2,
        ),
        shuttle,
        dict(
            shuttle, priority_x=8, shuttle_x=2.8, pace_v=7.8, enter_x=7, extra_x=0.56, floor_x=0.69
        ),
        dict(
            shuttle,
            priority_x=4,
            shuttle_x=1.5,
            hold=15,
            rate_v=1.5,
            enter_x=5,
            floor_x=0.64,
            extra_x=0.6,
        ),
        dict(
            shuttle,
            priority_x=2,
            shuttle_x=3,
            hold=15,
            extra_x=0.52,
            rate_v=1.5,
            floor_x=0.7,
            enter_x=6,
            benefit_x=4,
        ),
        dict(shuttle, witness_x=True, priority_x=4, hold=14, shuttle_x=2.2),
        dict(
            shuttle,
            witness_x=True,
            priority_x=1,
            enter_x=4,
            hold=15,
            floor_x=0.54,
            extra_x=0.36,
            shuttle_x=1.5,
            pace_v=8,
        ),
        dict(
            shuttle,
            crosscheck_x=True,
            enter_x=5,
            hold=11,
            floor_x=0.55,
            extra_x=0.37,
            shuttle_x=1.6,
            priority_x=5,
        ),
    ]


def trial(seed):
    seed, start = seed
    case = make_case(seed)
    rows = []
    for m in (True, False):
        if not m:
            case.incoming = {}
        for k, hp in enumerate(variants(m)):
            if k < start:
                continue
            row = run(case, hp)[0]["metrics"]
            rows.append(dict(row, policy=k))
    return rows


if __name__ == "__main__":
    import sys

    start = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    with ProcessPoolExecutor(HP["workers"]) as pool:
        rows = []
        for batch in pool.map(trial, [(s, start) for s in DEV]):
            rows.extend(batch)
            if len(rows) % 160 == 0:
                print(len(rows), flush=True)
    d = pd.DataFrame(rows)
    if start:
        before = pd.read_csv(TUNING)
        d = pd.concat([before[before.policy < start], d], ignore_index=True)
    d.to_csv(TUNING, index=False)
    print(
        d.groupby(["mixed", "policy"])[
            ["burned", "zero", "delivered", "fills", "empty_returns", "mana_used", "total"]
        ]
        .sum()
        .to_string()
    )
    print(d.loc[d.burned > 0, ["seed", "policy", "mixed", "distance"]])
