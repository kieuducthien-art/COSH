"""Simulate frozen 5O, 5S and 5AB on the same new fire, stock and pedestrian tracks."""

from concurrent.futures import ProcessPoolExecutor
import pandas as pd
from experiments import run_p5ab as prev, run_p5s
from experiments.baseline_p5p import old, ROOT, measure
from src.planners.rl_dqn.bundles import trip_counts
from src.simulation.cascade import make_case

HOLDOUT = range(680000, 680100)
DEV = range(620000, 620060)
STRESS = (*range(630000, 630100), *range(640000, 640100), *range(660000, 660100))
REFERENCES = {old.POLICY, run_p5s.POLICY, prev.POLICY}
CONTROL = ROOT / "results/p5ac_controls.csv"
BASE_MOVES = ROOT / "results/p5ac_baseline_transfers.csv"
REFERENCE = ROOT / "results/p5ac_baseline_orders.csv"


def references(seed):
    c = make_case(seed)
    rows, orders, moves = [], [], []
    for mixed in (True, False):
        if not mixed:
            c.incoming = {}
        for policy in (old, run_p5s, prev):
            data = policy.evaluate(c)
            if policy is old:
                measure(c, data)
            row = trip_counts(data, c.layout.floor.exit)
            row.update(
                boosts=0, blasts=len(c.fire.blasts), chain=sum(b[1] > 0 for b in c.fire.blasts)
            )
            rows.append(row)
            if policy is prev and seed in HOLDOUT:
                o, m = prev.review(data)
                orders.extend(o)
                moves.extend(m)
    return rows, orders, moves


if __name__ == "__main__":
    rows, orders, moves = [], [], []
    with ProcessPoolExecutor(6) as pool:
        for i, (r, o, m) in enumerate(pool.map(references, [*DEV, *STRESS, *HOLDOUT]), 1):
            rows.extend(r)
            orders.extend(o)
            moves.extend(m)
            if i % 20 == 0:
                print(i, flush=True)
    pd.DataFrame(rows).to_csv(CONTROL, index=False)
    pd.DataFrame(orders).to_csv(REFERENCE, index=False)
    pd.DataFrame(moves).to_csv(BASE_MOVES, index=False)
