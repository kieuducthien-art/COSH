"""Tune only on historical development seeds and previously observed incidents."""

from concurrent.futures import ProcessPoolExecutor
import pandas as pd
from experiments.train_p5r import ROOT, parameters, make_case, run
from experiments.baseline_p5p import stats
from experiments import run_p5q as prev

DEV = range(220000, 220100)
RISK = (
    172013,
    172060,
    173063,
    173073,
    173078,
    173086,
    144006,
    180087,
    181130,
    181267,
    180049,
    181277,
    181146,
    183024,
    183052,
    183169,
    184180,
    185053,
    185188,
    186096,
    186199,
    187005,
    187175,
    188108,
    191017,
    200107,
    200155,
    210022,
    210056,
    210131,
    210164,
    210190,
    220102,
    220128,
    188026,
    188098,
    188120,
    188048,
)
TUNING = ROOT / "results/p5r_calibration.csv"


def variants(m):
    hp = {
        **parameters(m),
        "rescue": True,
        "other_face": True,
        "open_pace": 7,
        "detour": 8,
        "depart": 5.25 if m else 5,
        "slack": 3 if m else 4,
        "launch_cost": 0.44 if m else 0.43,
        "fill_first": 0.1,
        "short": 1.8 if m else 0.8,
        "efficiency": 0.40 if m else 0.44,
        "backhaul": 0.08,
        "dispatch_rate": 0.1,
        "space": 0.05,
        "premium": 1.5,
        "q_weight": 0.5 if m else 0.36,
        "personal_space": 0.65 if m else 0.55,
    }
    return [
        {**hp, **v}
        for v in [
            dict(fill_window=14, launch_cost=0.45, fill_first=2),
            dict(
                fill_window=16,
                launch_cost=0.48,
                short=1.7,
                minimum_slack=6,
                fire_buffer=2,
                efficiency=0.42,
                fill_first=2,
                backhaul=0.15,
                premium=1.4,
                peer_fill=4,
                depart=5.5,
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
            if len(rows) % 150 == 0:
                print(len(rows), flush=True)
    d = pd.DataFrame(rows)
    d.to_csv(TUNING, index=False)
    c = pd.read_csv(prev.CHECK)
    print(stats(pd.concat([d[d.seed.isin(DEV)], c[c.seed.isin(DEV)]])).to_string())
    print(d[d.burned > 0][["seed", "mixed", "policy"]].to_string(index=False))
