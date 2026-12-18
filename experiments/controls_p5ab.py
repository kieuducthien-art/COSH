"""Freeze the three comparison policies on new shifts before scoring 5AB."""

from concurrent.futures import ProcessPoolExecutor
import pandas as pd
from experiments import run_p5s, run_p5aa as prev
from experiments.baseline_p5p import ROOT, make_case, measure, old
from src.planners.rl_dqn.bundles import trip_counts

CONTROL = ROOT / "results/p5ab_controls.csv"
HOLDOUT = range(570000, 570100)
DEV = prev.HOLDOUT
STRESS = prev.STRESS
REFERENCES = {old.POLICY, run_p5s.POLICY, prev.POLICY}


def references(seed):
    c = make_case(seed)
    rows = []
    for mixed in (True, False):
        if not mixed:
            c.incoming = {}
        for policy in (old, run_p5s, prev):
            data = policy.evaluate(c)
            if policy is old:
                measure(c, data)
            rows.append(trip_counts(data, c.layout.floor.exit))
    return rows


if __name__ == "__main__":
    with ProcessPoolExecutor(6) as pool:
        rows = []
        for batch in pool.map(references, HOLDOUT):
            rows.extend(batch)
            if len(rows) % 60 == 0:
                print(len(rows), flush=True)
    table = pd.DataFrame(rows)
    assert set(table.policy) == REFERENCES and not table.duplicated(prev.KEY).any()
    table.to_csv(CONTROL, index=False)
