"""Reproduce the initial, unsafe 5AB trial without the deployment guard."""

from concurrent.futures import ProcessPoolExecutor
import pandas as pd
from experiments.controls_p5ab import references
from experiments.run_p5ab import (
    ROOT,
    PILOT,
    PILOT_SOURCE,
    HP,
    KEY,
    make_case,
    profile,
    run,
    variants,
)


def pilot(seed):
    c = make_case(seed)
    rows = []
    for mixed in (True, False):
        if not mixed:
            c.incoming = {}
        result, _ = run(c, variants(mixed)[profile(c)])
        rows.append(result["metrics"])
    return rows, references(seed)


if __name__ == "__main__":
    trial, base = [], []
    with ProcessPoolExecutor(HP["workers"]) as pool:
        for rows, control in pool.map(pilot, PILOT):
            trial.extend(rows)
            base.extend(control)
    candidate, baseline = pd.DataFrame(trial), pd.DataFrame(base)
    combined = pd.concat([candidate, baseline[candidate.columns]], ignore_index=True)
    assert len(combined) == len(PILOT) * 8 and not combined.duplicated(KEY).any()
    baseline.to_csv(PILOT_SOURCE, index=False)
    combined.to_csv(ROOT / "results/p5ab_pilot_holdout.csv", index=False)
