"""Recompute the deployment from initial conditions. Do not read future frames for bids."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import pandas as pd
from experiments import passage_p5ac as trial
from experiments.crossing_p5ac import audit
from experiments.short_p5ac import FAULTS, MEASURES
from src.core.heuristics import manhattan
from src.planners.rl_dqn.horizon import corner
from src.planners.rl_dqn.side_aisle import SideAisle, SideDispatch

training = trial.training
LABEL = trial.LABEL
KNOWN = (*trial.DEV, *trial.REVIEW)
FRESH = range(903000, 903120)
OUT = trial.OUT


def evaluate(case, *, bay=True, before=False, repair=True):
    mixed = bool(case.incoming)
    (point,) = case.frame(0)
    dock = case.layout.floor.exit
    gap = min(manhattan(point, s) for s in case.goods)
    price = 1.23 if mixed else 0.94
    cfg = dict(
        training.settings(mixed),
        price3=price,
        credit3=price * 49,
        tail3=0.86 if mixed else 0.65,
        team4=0.92 if mixed else 0.55,
        q_v2=0.20,
        delay3=7,
        triple=1,
        initial_gap=gap,
        bay=bay,
        repair=repair,
        choke=any(y <= 2 and dock[1] - x <= 4 for y, x in case.goods),
        compact=corner(case),
    )
    nets = trial.untrained() if before else training.models()
    data = training.run(case, cfg, nets, vehicle=SideAisle, dispatcher=SideDispatch)[0]
    data["metrics"]["policy"] = LABEL
    return data


def simulate(seed, *, group):
    rows = []
    events = []
    case = training.make_case(seed)
    for mixed in (True, False):
        if not mixed:
            case.incoming = {}
        data = evaluate(
            case, bay=group != "no_bay", before=group == "before", repair=group != "known"
        )
        row, moves = audit(case, data)
        rows.append(row)
        events.extend(moves)
        if group == "fresh":
            rows.append(audit(case, trial.previous.evaluate(case))[0])
    if group == "fresh":
        from experiments.controls_p5ac import references

        rows.extend(references(seed)[0])
    return rows, events


def generate(group):
    seeds = FRESH if group == "fresh" else KNOWN if group in ("known", "repair") else trial.DEV
    rows = []
    events = []
    with ProcessPoolExecutor(7) as pool:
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
    df.to_csv(OUT / f"p5ac_passage_{group}.csv", index=False)
    pd.DataFrame(events).to_csv(OUT / f"p5ac_passage_{group}_events.csv", index=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("group", choices=["repair", "known", "no_bay", "before", "fresh"])
    generate(parser.parse_args().group)
