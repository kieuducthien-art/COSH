"""Matched 5AC.18 scenarios. Compare the learned marginal cost of a peer pickup."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache, partial
import pandas as pd

from experiments import select_tour_p5ac as previous
from experiments import train_peer_p5ac as training
from experiments.controls_p5ac import references
from experiments.crossing_p5ac import audit
from experiments.short_p5ac import FAULTS, MEASURES

LABEL = training.LABEL
OUT = previous.trial.OUT
KNOWN = (*previous.RECHECK, *previous.TEST)
DEV = KNOWN[:240]
FRESH = range(993000, 993120)
GROUPS = {
    "warm": DEV,
    "solo": DEV,
    "after": DEV,
    "regression": KNOWN[240:],
    "reserve": KNOWN,
    "validation_guard": range(992000, 992064),
    "local_dev": DEV,
    "local_validation": range(992000, 992064),
    "release": KNOWN,
    "fresh": FRESH,
}
initial = lru_cache(maxsize=1)(training.initial)


def evaluate(case, *, group="after"):
    return training.rollout(
        case,
        initial() if group == "warm" else training.models(),
        exchange=group != "solo",
        reserve="local"
        if group in ("local_dev", "local_validation", "release", "fresh")
        else group in ("reserve", "validation_guard"),
    )[0]


def simulate(seed, *, group):
    c = training.make_case(seed)
    rows, moves = [], []
    for mixed in (True, False):
        if not mixed:
            c.incoming = {}
        row, events = audit(c, evaluate(c, group=group))
        rows.append(row)
        moves.extend(events)
        if group == "fresh":
            rows.append(audit(c, previous.evaluate(c))[0])
    if group == "fresh":
        rows.extend(references(seed)[0])
    return rows, moves


def path(group):
    return OUT / f"p5ac_peer_{group}.csv"


def generate(group):
    rows, moves = [], []
    with ProcessPoolExecutor(8) as pool:
        seeds = GROUPS[group]
        for i, (batch, events) in enumerate(pool.map(partial(simulate, group=group), seeds), 1):
            rows.extend(batch)
            moves.extend(events)
            if i % 240 == 0 or i == len(seeds):
                d = pd.DataFrame(rows)
                print(group, i, d.groupby("policy")[MEASURES[:6]].sum().to_string(), flush=True)
                print(
                    d[(d.policy == LABEL) & d[FAULTS + ["depleted"]].gt(0).any(axis=1)][
                        ["seed", "mixed"]
                    ].values.tolist(),
                    flush=True,
                )
    pd.DataFrame(rows).to_csv(path(group), index=False)
    pd.DataFrame(moves).to_csv(path(group + "_events"), index=False)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("groups", choices=list(GROUPS), nargs="+")
    for tag in p.parse_args().groups:
        generate(tag)
