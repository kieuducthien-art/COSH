"""Post-calibration replication, kept apart from the dashboard's development cohorts."""

from concurrent.futures import ProcessPoolExecutor
from itertools import product
import pandas as pd
from experiments.run_p5n import ROOT, evaluate, train, baseline

HOLDOUT = ROOT / "results/p5n_holdout.csv"


def pair(job):
    zone, seed = job
    case = train.make_case(1, zone, seed, True)
    rows = []
    for mixed in (True, False):
        if not mixed:
            case.incoming = {}
        for policy in (baseline, evaluate):
            rows.append(policy(case, zone)["metrics"])
    return rows


if __name__ == "__main__":
    with ProcessPoolExecutor(10) as pool:
        jobs = product(("far", "near"), range(154000, 154030))
        data = pd.DataFrame(row for batch in pool.map(pair, jobs) for row in batch)
    data.to_csv(HOLDOUT, index=False)
    print(
        data.groupby(["fire", "mixed", "policy"])
        .agg(
            {
                "delivered": "mean",
                "mana_used": "mean",
                "turn_cost": "mean",
                "fills": "sum",
                "minimum": "min",
                "burned": "sum",
                "zero": "sum",
            }
        )
        .to_string()
    )
