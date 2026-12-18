"""Profile selection on the 60 development histories only."""

from concurrent.futures import ProcessPoolExecutor
import pandas as pd
from experiments.controls_p5ac import DEV
from experiments.train_p5ac import parameters, make_case, run, HP, ROOT

TUNING = ROOT / "results/p5ac_exploration.csv"


def variants(m):
    hp = parameters(m)
    lean = dict(
        hp,
        min_pick_y=0.43,
        min_fill_y=0.36,
        hold=12,
        exposure_ac=0.82,
        weight_ab=1.6,
        start_ac=8,
        launch_aa=0.75,
        extra_x=0.38,
        shuttle_x=3.6,
        trigger_ac=5,
    )
    fast = dict(
        hp,
        min_pick_y=0.16,
        min_fill_y=0.14,
        extra_x=0.14,
        shuttle_x=1.2,
        hold=4,
        pace_v=9.0,
        start_ac=40,
        launch_aa=0.15,
        fill_ac=42,
        yield_ac=10,
    )
    return [
        hp,
        lean,
        fast,
        dict(lean, witness_ac=True),
        dict(hp, witness_ac=True, wide_v=50),
        dict(
            fast,
            trigger_ac=5,
            priority_x=3,
            shuttle_x=4,
            weight_ab=0.5,
            hold=10,
            fill_ac=62,
            rate_aa=7,
            paired_aa=4,
            enter_x=0,
        ),
        dict(
            fast,
            trigger_ac=5,
            rate_aa=10,
            weight_ab=0.45,
            hold=14,
            fill_ac=60,
            priority_x=1,
            shuttle_x=3.1,
            enter_x=0,
            follow_z=11,
            min_pick_y=0.38,
            extra_x=0.12,
            floor_x=0.51,
            launch_aa=1,
            exposure_ac=0.82,
        ),
        dict(
            hp,
            min_pick_y=0.38,
            min_fill_y=0.3,
            trigger_ac=5,
            weight_ab=0.65,
            rate_aa=6,
            launch_aa=0.75,
            hold=12,
            shuttle_x=2.1,
            priority_x=2,
            reach_x=25,
            pace_v=8.6,
            extra_x=0.16,
            floor_x=0.48,
        ),
        dict(
            fast,
            trigger_ac=5,
            start_ac=10,
            exposure_ac=1,
            rate_aa=8,
            hold=14,
            weight_ab=1.2,
            min_pick_y=0.36,
            min_fill_y=0.29,
            launch_aa=0.9,
            reach_x=25,
            priority_x=0,
            fill_ac=48,
            fill_v=18,
            shuttle_x=1.2,
        ),
        dict(
            hp,
            trigger_ac=5,
            enter_x=0,
            hold=11,
            rate_aa=4,
            priority_x=2,
            reach_x=23,
            min_pick_y=0.33,
            min_fill_y=0.26,
            shuttle_x=2,
            exposure_ac=0.75,
            pace_v=9.5,
            weight_ab=0.5,
            launch_aa=0.8,
            fill_v=26,
        ),
    ]


def trial(seed):
    rows = []
    c = make_case(seed)
    for m in (True, False):
        if not m:
            c.incoming = {}
        for k, hp in enumerate(variants(m)):
            data, _ = run(c, hp)
            rows.append(dict(data["metrics"], policy=k, transfers=len(data["transfers"])))
    return rows


if __name__ == "__main__":
    with ProcessPoolExecutor(HP["workers"]) as pool:
        d = pd.DataFrame(r for batch in pool.map(trial, DEV) for r in batch)
    d.to_csv(TUNING, index=False)
    print(
        d.groupby(["mixed", "policy"])[
            [
                "delivered",
                "fills",
                "mana_used",
                "empty_returns",
                "burned",
                "unfinished",
                "total",
                "boosts",
            ]
        ]
        .sum()
        .to_string()
    )
    print(d[d.unfinished > 0].groupby("seed").size())
