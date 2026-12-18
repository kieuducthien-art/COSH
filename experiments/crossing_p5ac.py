"""Test a geometry-dependent gate on paired shifts with identical fire and inventory."""

from concurrent.futures import ProcessPoolExecutor
import argparse

import pandas as pd
from experiments import short_p5ac as previous, groups_p5ac as group
from experiments.controls_p5ac import references
from experiments.train_p5ac import run
from src.planners.rl_dqn.crossing_time import (
    CrossingVehicle,
    DetourDispatch,
    EdgeVehicle,
    EscapeEdgeVehicle,
    EscapeVehicle,
    GuardedVehicle,
)

LABEL = "5AC.6 Double-DQN"
KNOWN = (*group.KNOWN, *group.FRESH)
PILOT = range(750000, 750200)
VALIDATION = range(760000, 760200)
FRESH = range(770000, 770200)
OUT = group.OUT
CHECK = OUT / "p5ac_crossing_check.csv"
GUARDS = OUT / "p5ac_crossing_guards.csv"
PILOT_FILE = OUT / "p5ac_crossing_pilot.csv"
TEST = OUT / "p5ac_crossing_test.csv"
EVENTS = OUT / "p5ac_crossing_events.csv"


def profile(mixed):
    return dict(
        group.profile(mixed),
        pace5=4.85,
        pace6=7.2,
        gate6=5.2,
        relay6=0.52,
        price3=1.36 if mixed else 0.93,
        tail3=0.55 if mixed else 0.70,
        delay3=10,
        long4=2,
        max4=31,
        credit3=56,
        team4=0.5,
        triple=2,
        solo3=25,
        space4=4,
        early4=0.22,
    )


def exposed(case):
    # A radius-two burst within three rows of the north edge can
    # leave just one aisle. Keep the short policy for this entire shift.
    return any(y <= 3 for y, x in case.goods)


def evaluate(case, *, pilot=False, intermediate=False):
    mixed = bool(case.incoming)
    nets = group.models() if mixed else group.frozen()
    if exposed(case):
        if pilot:
            data = previous.evaluate(case)
        else:
            data, _ = run(
                case,
                previous.profile(mixed),
                nets,
                dispatcher=previous.ShortDispatch,
                vehicle=EdgeVehicle if intermediate else EscapeEdgeVehicle,
            )
    else:
        data, _ = run(
            case,
            dict(profile(mixed), prevent_convoy=not pilot),
            nets,
            dispatcher=DetourDispatch,
            vehicle=CrossingVehicle
            if pilot
            else (GuardedVehicle if intermediate else EscapeVehicle),
        )
    data["metrics"]["policy"] = LABEL
    return data


def audit(c, data):
    safety = group.verify(c, data)
    moves = group.review(data)[1]
    row = dict(
        data["metrics"],
        exposed=exposed(c),
        conflicts=safety["conflicts"],
        swaps=safety["swaps"],
        midpoint_conflicts=previous.intermediate_conflicts(c, data),
        transfers=len(moves),
        fulfilled=sum(m["delivered"] > 0 for m in moves),
        recovered=sum(m["delivered"] for m in moves),
    )
    return row, moves


def trial(seed):
    fresh = seed in FRESH
    rows = references(seed)[0] if fresh else []
    case = group.make_case(seed)
    events = []
    for mixed in (True, False):
        if not mixed:
            case.incoming = {}
        if fresh:
            rows.append(audit(case, previous.evaluate(case))[0])
        if seed in PILOT or seed in VALIDATION:
            early = audit(
                case, evaluate(case, pilot=seed in PILOT, intermediate=seed in VALIDATION)
            )[0]
            early["policy"] = (
                "5AC.6-pilot Double-DQN" if seed in PILOT else "5AC.6-intermediate Double-DQN"
            )
            rows.append(early)
        row, moves = audit(case, evaluate(case))
        events.extend(moves)
        rows.append(row)
    return rows, events


def generate(seeds, output):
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
                        if r["policy"] == LABEL and any(r[k] for k in previous.FAULTS)
                    ],
                    flush=True,
                )
    df = pd.DataFrame(rows)
    print(df.groupby("policy")[previous.MEASURES].sum().to_string())
    df.to_csv(output, index=False)
    previous.check_safety(df[df.policy == LABEL])
    if output == TEST:
        pd.DataFrame(events).to_csv(EVENTS, index=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("phase", choices=["check", "pilot", "guard", "test"])
    phase = parser.parse_args().phase
    if phase == "pilot":
        generate(PILOT, PILOT_FILE)
    elif phase == "guard":
        generate(VALIDATION, GUARDS)
    elif phase == "check":
        generate(KNOWN, CHECK)
    else:
        generate(FRESH, TEST)
