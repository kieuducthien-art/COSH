"""First pass on 200 new warehouses. Never replace the independent ledger with a repair."""

from concurrent.futures import ProcessPoolExecutor
import pandas as pd
from experiments import escape_p5ac as study
from experiments.controls_p5ac import references

SEEDS = range(840000, 840200)
OUT = study.prior.OUT
TEST = OUT / "p5ac_escape_external.csv"
LEDGER = OUT / "p5ac_escape_external_events.csv"


RETEST = OUT / "p5ac_escape_review.csv"
REVIEW_EVENTS = OUT / "p5ac_escape_review_events.csv"


def trial(seed, initial=True):
    rows = references(seed)[0]
    case = study.training.make_case(seed)
    events = []
    for mixed in (True, False):
        if not mixed:
            case.incoming = {}
        rows.append(study.prior.base.audit(case, study.prior.evaluate(case))[0])
        row, moves = study.prior.base.audit(case, study.evaluate(case, initial=initial))
        row["fallback"] = study.use_prior(case, initial=initial)
        rows.append(row)
        events.extend(moves)
    return rows, events


if __name__ == "__main__":
    import argparse
    from functools import partial

    parser = argparse.ArgumentParser()
    parser.add_argument("--review", action="store_true")
    review = parser.parse_args().review
    rows, events = [], []
    with ProcessPoolExecutor(7) as pool:
        for i, (r, m) in enumerate(pool.map(partial(trial, initial=not review), SEEDS), 1):
            rows.extend(r)
            events.extend(m)
            if i % 50 == 0:
                print(i, flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(RETEST if review else TEST, index=False)
    pd.DataFrame(events).to_csv(REVIEW_EVENTS if review else LEDGER, index=False)
    print(df.groupby("policy")[study.MEASURES].sum().to_string())
    print(
        df[(df.policy == study.LABEL) & df[study.FAULTS].gt(0).any(axis=1)][
            ["seed", "mixed", *study.FAULTS]
        ]
    )
