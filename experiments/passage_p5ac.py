"""Matched replays for departure and transfer learning on the 13–18 cell band."""

from concurrent.futures import ProcessPoolExecutor
from functools import partial, lru_cache
import pandas as pd
from experiments import train_passage_p5ac as training
from experiments import horizon_p5ac as previous
from experiments.crossing_p5ac import audit
from experiments.short_p5ac import FAULTS, MEASURES

OUT = previous.OUT
LABEL = training.LABEL
DEV = previous.DEV
REVIEW = (*previous.FRESH, *previous.BLIND, *previous.INDEPENDENT, *previous.FINAL_SAMPLE)
PILOT = OUT / "p5ac_passage_pilot.csv"
EVENTS = OUT / "p5ac_passage_pilot_events.csv"
CONTROL = OUT / "p5ac_passage_untrained.csv"


@lru_cache
def untrained():
    return training.initial()


def evaluate(case, *, before=False):
    nets = untrained() if before else training.models()
    cfg = training.settings(bool(case.incoming))
    return training.rollout(case, cfg, nets)[0]


def trial(seed, before=False):
    rows = []
    ledger = []
    case = training.make_case(seed)
    for mixed in (True, False):
        if not mixed:
            case.incoming = {}
        row, events = audit(case, evaluate(case, before=before))
        rows.append(row)
        ledger.extend(events)
    return rows, ledger


def run(seeds, out, moves=None, before=False):
    rows = []
    ledger = []
    with ProcessPoolExecutor(7) as pool:
        for i, (batch, events) in enumerate(pool.map(partial(trial, before=before), seeds), 1):
            rows.extend(batch)
            ledger.extend(events)
            if i % 60 == 0 or i == len(seeds):
                d = pd.DataFrame(rows)
                print(i, d.groupby(["mixed"])[MEASURES[:6]].sum().to_string(), flush=True)
                faults = d[d[FAULTS].gt(0).any(axis=1)]
                print(faults[["seed", "mixed"]].values.tolist(), flush=True)
    d.to_csv(out, index=False)
    if moves is not None:
        pd.DataFrame(ledger).to_csv(moves, index=False)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("group", choices=("pilot", "untrained", "review"))
    group = parser.parse_args().group
    if group == "pilot":
        run(DEV, PILOT, EVENTS)
    elif group == "untrained":
        run(DEV, CONTROL, before=True)
    else:
        run(REVIEW, OUT / "p5ac_passage_review.csv", OUT / "p5ac_passage_review_events.csv")
