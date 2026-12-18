"""Evaluate the guarded lane policy on historical and untouched warehouse pairs."""

import argparse
from functools import lru_cache
from concurrent.futures import ProcessPoolExecutor

import pandas as pd
from experiments import train_lane_p5ac as training, window_p5ac as prior
from experiments import short_p5ac as screen
from experiments.controls_p5ac import references
from src.planners.rl_dqn.lane_value import LaneDispatch, ProtectedLaneVehicle, DockLaneVehicle

LABEL = training.LABEL
BEFORE = "5AC.8 frozen"
KNOWN = (*prior.KNOWN, *prior.FRESH)
GUARDS = prior.GUARDS
FRESH = range(790000, 790200)
OUT = prior.OUT
TEST = OUT / "p5ac_lane_test.csv"
CHECK = OUT / "p5ac_lane_check.csv"
ABLATION = OUT / "p5ac_lane_frozen.csv"
EVENTS = OUT / "p5ac_lane_events.csv"


@lru_cache
def frozen():
    return training.initial()


def profile(mixed):
    return dict(
        training.settings(mixed),
        release8=True,
        price3=1.36 if mixed else 0.79,
        solo3=41 if mixed else 40,
        tail3=0.68 if mixed else 0.66,
        credit3=72 if mixed else 64,
        space4=2 if mixed else 3,
        cut8=2.6 if mixed else 3,
        cheap8=2.2 if mixed else 2,
        fast8=20 if mixed else 24,
        ahead8=8,
        team4=0.33 if mixed else 0.50,
        q_v2=0.16,
    )


def evaluate(case, *, control=False):
    mixed = bool(case.incoming)
    if mixed and not prior.base.exposed(case):
        # With no fragile top lane, retain the existing mixed-order policy.
        data = prior.evaluate(case)
    else:
        data, _ = training.run(
            case,
            profile(mixed),
            frozen() if control else training.models(),
            dispatcher=LaneDispatch,
            vehicle=DockLaneVehicle if mixed else ProtectedLaneVehicle,
        )
    data["metrics"]["policy"] = BEFORE if control else LABEL
    return data


def trial(seed):
    fresh = seed in FRESH
    rows = references(seed)[0] if fresh else []
    case = training.make_case(seed)
    events = []
    for mixed in (True, False):
        if not mixed:
            case.incoming = {}
        if fresh:
            rows.append(prior.base.audit(case, prior.evaluate(case))[0])
            rows.append(prior.base.audit(case, evaluate(case, control=True))[0])
        row, moves = prior.base.audit(case, evaluate(case))
        events.extend(moves)
        rows.append(row)
    return rows, events


def generate(seeds, dest):
    rows, events = [], []
    with ProcessPoolExecutor(8) as pool:
        for i, (batch, moves) in enumerate(pool.map(trial, seeds), 1):
            rows.extend(batch)
            events.extend(moves)
            if i % 100 == 0:
                print(
                    i,
                    [
                        (r["seed"], r["mixed"])
                        for r in rows
                        if r["policy"] == LABEL and any(r[k] for k in screen.FAULTS)
                    ],
                    flush=True,
                )
    data = pd.DataFrame(rows)
    data[data.policy != BEFORE].to_csv(dest, index=False)
    print(data.groupby("policy")[screen.MEASURES].sum().to_string())
    if dest == TEST:
        data[data.policy == BEFORE].to_csv(ABLATION, index=False)
        pd.DataFrame(events).to_csv(EVENTS, index=False)
    screen.check_safety(data[data.policy == LABEL])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("phase", choices=["check", "test", "replay"])
    phase = parser.parse_args().phase
    if phase == "check":
        generate((*KNOWN, *GUARDS), CHECK)
    elif phase == "test":
        generate(FRESH, TEST)
    else:
        from experiments.replay_cadence_p5ac import export

        export(TEST, FRESH, LABEL, evaluate, training.ROOT / "docs/lane-runs.js")
