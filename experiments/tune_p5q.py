"""Calibrate dispatch only on legacy development shifts with matched historical controls."""

from concurrent.futures import ProcessPoolExecutor
import pandas as pd
from experiments.train_p5q import ROOT, parameters, make_case, run
from experiments.baseline_p5p import stats
from experiments import run_p5p as prev

DEV = range(188000, 188100)
TUNING = ROOT / "results/p5q_calibration.csv"


def variants(m):
    base = {
        **parameters(m),
        "frontier": True,
        "window_pace": 7,
        "fire_buffer": 3,
        "resupply": 40,
        "minimum_slack": 5,
        "dock_side": 0.15,
        "slack": 4,
        "detour": 8,
        "profile_lane": True,
    }
    if m:
        base.update(
            launch_cost=0.44,
            short=1.6,
            efficiency=0.45,
            min_rate=0.12,
            premium=1,
            cluster=0.12,
            personal_space=0.38,
            peer_fill=3.5,
            pair_bonus=5,
            q_weight=0.5,
        )
    else:
        base.update(
            launch_cost=0.43,
            short=0.8,
            efficiency=0.44,
            min_rate=0.13,
            premium=1.5,
            cluster=0.25,
            q_weight=0.36,
        )
    return [
        {**base, **patch}
        for patch in [
            dict(finish_local=5, clearance_rate=5, depart=5),
            dict(
                finish_local=5,
                clearance_rate=5,
                depart=4.75,
                short=2.2,
                efficiency=0.42,
                peer_fill=4,
                personal_space=0.55,
                resupply=36,
                launch_cost=0.45,
            ),
            dict(
                finish_local=6,
                clearance_rate=5,
                depart=5.25,
                short=1.8,
                efficiency=0.40,
                slack=3,
                fire_buffer=3,
                personal_space=0.65,
                premium=1.5,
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
    from experiments.run_p5q import STRESS

    with ProcessPoolExecutor(8) as pool:
        rows = []
        for group in pool.map(trial, [*DEV, *STRESS[100:143]]):
            rows.extend(group)
            if len(rows) % 120 == 0:
                print(len(rows), flush=True)
    d = pd.DataFrame(rows)
    d.to_csv(TUNING, index=False)
    c = pd.read_csv(prev.CHECK)
    print(stats(pd.concat([d[d.seed.isin(DEV)], c[c.seed.isin(DEV)]])).to_string())
    print(stats(d).to_string())
    print(d[d.burned > 0][["seed", "mixed", "policy"]].to_string(index=False))
