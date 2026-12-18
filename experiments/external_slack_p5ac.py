"""Predefined holdout. Evaluate all arms on both modes, preserving the first ledger."""

from concurrent.futures import ProcessPoolExecutor
import pandas as pd
from experiments import slack_p5ac as study
from experiments.controls_p5ac import references

SEEDS = range(870000, 870200)
TEST = study.OUT / "p5ac_slack_external.csv"
LEDGER = study.OUT / "p5ac_slack_external_events.csv"


def trial(seed):
    rows = references(seed)[0]
    case = study.prior.training.make_case(seed)
    events = []
    for mixed in (True, False):
        if not mixed:
            case.incoming = {}
        old = study.prior.evaluate(case)
        audit = study.prior.prior.base.audit
        rows.append(audit(case, old)[0])
        row, moves = audit(case, study.evaluate(case, initial=True))
        rows.append(row)
        events.extend(moves)
    return rows, events


if __name__ == "__main__":
    rows, events = [], []
    with ProcessPoolExecutor(8) as pool:
        for i, (part, moves) in enumerate(pool.map(trial, SEEDS), 1):
            rows.extend(part)
            events.extend(moves)
            if i % 50 == 0:
                print(i, flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(TEST, index=False)
    pd.DataFrame(events).to_csv(LEDGER, index=False)
    print(df.groupby("policy")[study.prior.MEASURES].sum().to_string())
    candidate = df[df.policy == study.LABEL]
    print(
        candidate[candidate[study.prior.FAULTS].gt(0).any(axis=1)][
            ["seed", "mixed", *study.prior.FAULTS]
        ]
    )
