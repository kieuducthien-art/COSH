"""Independent first-pass evaluation, with twenty warehouses per initial distance."""

from concurrent.futures import ProcessPoolExecutor
import pandas as pd
from experiments import release_balance_p5ac as study
from experiments.controls_p5ac import references
from experiments.crossing_p5ac import audit
from experiments.short_p5ac import MEASURES, FAULTS

SEEDS = range(890000, 890120)
TEST = study.OUT / "p5ac_balance_external.csv"
LEDGER = study.OUT / "p5ac_balance_external_events.csv"


RECHECK = study.OUT / "p5ac_balance_recheck.csv"
RECHECK_EVENTS = study.OUT / "p5ac_balance_recheck_events.csv"
BLIND = range(891000, 891120)
CONFIRM = study.OUT / "p5ac_balance_confirm.csv"
CONFIRM_EVENTS = study.OUT / "p5ac_balance_confirm_events.csv"


def trial(seed, original=False):
    rows = references(seed)[0]
    c = study.review.training.make_case(seed)
    events = []
    for mixed in (True, False):
        if not mixed:
            c.incoming = {}
        prior = study.prior.evaluate(c)
        rows.append(audit(c, prior)[0])
        row, moves = audit(c, study.evaluate(c, original=original))
        row["fallback"] = study.use_prior(c)
        rows.append(row)
        events.extend(moves)
    return rows, events


if __name__ == "__main__":
    import argparse
    from functools import partial

    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=["original", "recheck", "confirm"])
    args = parser.parse_args()
    seeds, path, ledger = {
        "original": (SEEDS, TEST, LEDGER),
        "recheck": (SEEDS, RECHECK, RECHECK_EVENTS),
        "confirm": (BLIND, CONFIRM, CONFIRM_EVENTS),
    }[args.stage]
    rows, events = [], []
    with ProcessPoolExecutor(7) as pool:
        for i, (r, m) in enumerate(
            pool.map(partial(trial, original=args.stage == "original"), seeds), 1
        ):
            rows.extend(r)
            events.extend(m)
            if i % 40 == 0:
                print(i, flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(path, index=False)
    pd.DataFrame(events).to_csv(ledger, index=False)
    print(df.groupby("policy")[MEASURES].sum().to_string())
    candidate = df[df.policy == study.LABEL]
    print(candidate[candidate[FAULTS].gt(0).any(axis=1)][["seed", "mixed", *FAULTS]])
