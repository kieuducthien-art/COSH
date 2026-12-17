"""Select dispatch settings on the historical 5U cohort only."""

from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import pandas as pd
import sys
from experiments.train_p5v import ROOT, parameters, make_case, run
from experiments.baseline_p5p import stats
from experiments import run_p5u as prev

DEV = prev.HOLDOUT
TUNING = ROOT / "results/p5v_calibration.csv"


def preliminary(m):
    """Before adding the two crossing guards. Kept to reproduce failure cases."""
    base = parameters(m)
    return [
        base,
        dict(
            base,
            pace_v=7.1,
            launch_v=3,
            price_v=0.62,
            hold=9,
            reach_v=32,
            join_v=0.8,
            fill_v=10,
            rate_v=3.2,
        ),
        dict(
            base, price_v=0.67, pace_v=6.5, launch_v=6, reach_v=29, fill_v=11, hold=11, extra_v=0.65
        ),
        dict(
            base,
            price_v=0.57,
            pace_v=7.2,
            launch_v=3,
            reach_v=30,
            fill_v=13,
            hold=7,
            extra_v=0.72,
            join_v=2.6,
            value_v=5,
        ),
    ]


@lru_cache
def variants(m):
    base = dict(parameters(m), crossing_v=True)
    return [
        dict(
            base,
            price_v=0.57,
            pace_v=7.0,
            launch_v=5,
            reach_v=31,
            fill_v=14,
            hold=7,
            extra_v=0.42,
            join_v=3,
            value_v=5,
        ),
        dict(
            base,
            pace_v=7.15,
            launch_v=6,
            price_v=0.59,
            hold=8,
            reach_v=30,
            join_v=1.5,
            fill_v=20,
            rate_v=3,
            cut_v=12,
            extra_v=0.4,
        ),
        dict(
            base, price_v=0.67, pace_v=6.5, launch_v=6, reach_v=29, fill_v=11, hold=11, extra_v=0.65
        ),
        dict(
            base,
            price_v=0.60,
            pace_v=7.65,
            launch_v=7,
            reach_v=30,
            fill_v=15,
            hold=8,
            extra_v=0.48,
            join_v=1.6,
            value_v=4,
            cut_v=12,
        ),
        dict(
            base,
            price_v=0.58,
            pace_v=7.45,
            launch_v=6,
            reach_v=32,
            fill_v=22,
            hold=8,
            extra_v=0.35,
            join_v=1.7,
            value_v=5,
            restock_v=True,
            depart_v=46,
            service_v=5.2,
        ),
        dict(
            base,
            price_v=0.55,
            pace_v=7.85,
            launch_v=8,
            reach_v=32,
            fill_v=18,
            hold=7,
            extra_v=0.32,
            join_v=1.2,
            value_v=4,
            restock_v=True,
            depart_v=50,
            service_v=5.5,
            cut_v=14,
        ),
        dict(
            base,
            pace_v=7.15,
            launch_v=6,
            price_v=0.59,
            hold=8,
            reach_v=30,
            join_v=1.5,
            fill_v=20,
            rate_v=3,
            cut_v=12,
            extra_v=0.4,
            wide_v=16,
        ),
        dict(
            base,
            pace_v=7.45,
            launch_v=6,
            price_v=0.58,
            hold=8,
            reach_v=32,
            join_v=1.7,
            fill_v=22,
            value_v=5,
            extra_v=0.35,
            restock_v=True,
            depart_v=46,
            service_v=5.2,
            wide_v=12,
        ),
    ]


def trial(seed):
    c = make_case(seed)
    rows = []
    for m in (True, False):
        if not m:
            c.incoming = {}
        candidates = preliminary if "--preliminary" in sys.argv else variants
        for i, h in enumerate(candidates(m)):
            data, _ = run(c, h)
            rows.append({**data["metrics"], "policy": str(i)})
    return rows


if __name__ == "__main__":
    with ProcessPoolExecutor(3) as pool:
        rows = []
        for group in pool.map(trial, DEV):
            rows.extend(group)
            if len(rows) % 120 == 0:
                print(len(rows), flush=True)
    d = pd.DataFrame(rows)
    output = TUNING.with_name("p5v_preliminary.csv") if "--preliminary" in sys.argv else TUNING
    d.to_csv(output, index=False)
    g = pd.concat([d, pd.read_csv(prev.CHECK)])
    print(stats(g).to_string())
    print(g.groupby(["mixed", "policy"])[["empty_returns", "multi", "paired", "returns"]].sum())
    print(d[d.burned > 0][["seed", "mixed", "policy"]].to_string(index=False))
