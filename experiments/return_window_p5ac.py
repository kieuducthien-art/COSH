"""5AC.15 matched experiments. A warehouse always runs both order modes."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache, partial

import pandas as pd

from experiments import side_aisle_p5ac as previous
from experiments import train_window_p5ac as training
from experiments.controls_p5ac import references
from experiments.crossing_p5ac import audit
from experiments.short_p5ac import FAULTS, MEASURES

LABEL = training.LABEL
OUT = previous.OUT
KNOWN = (*previous.KNOWN, *previous.FRESH)
FRESH = range(913000, 913120)
GROUPS = {
    "before": KNOWN[:240],
    "known": KNOWN,
    "release": KNOWN,
    "validation_retest": range(912000, 912048),
    "fresh": FRESH,
}
initial = lru_cache(maxsize=1)(training.initial)


def evaluate(case, *, before=False, pilot=False):
    return training.rollout(
        case, initial() if before else training.models(), protected=not (before or pilot)
    )[0]


def simulate(seed, *, group):
    rows = []
    moves = []
    case = training.make_case(seed)
    for mixed in (True, False):
        if not mixed:
            case.incoming = {}
        row, events = audit(case, evaluate(case, before=group == "before", pilot=group == "known"))
        rows.append(row)
        moves.extend(events)
        if group == "fresh":
            rows.append(audit(case, previous.evaluate(case))[0])
    if group == "fresh":
        rows.extend(references(seed)[0])
    return rows, moves


def generate(group):
    seeds = GROUPS[group]
    rows = []
    events = []
    with ProcessPoolExecutor(8) as pool:
        for i, (batch, moves) in enumerate(pool.map(partial(simulate, group=group), seeds), 1):
            rows.extend(batch)
            events.extend(moves)
            if i % 120 == 0 or i == len(seeds):
                df = pd.DataFrame(rows)
                print(i, df.groupby("policy")[MEASURES[:6]].sum().to_string(), flush=True)
                print(
                    df[(df.policy == LABEL) & df[FAULTS].gt(0).any(axis=1)][
                        ["seed", "mixed"]
                    ].values.tolist(),
                    flush=True,
                )
    pd.DataFrame(rows).to_csv(OUT / f"p5ac_window_{group}.csv", index=False)
    pd.DataFrame(events).to_csv(OUT / f"p5ac_window_{group}_events.csv", index=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("groups", choices=list(GROUPS), nargs="+")
    for group in parser.parse_args().groups:
        generate(group)
