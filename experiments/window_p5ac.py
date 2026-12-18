"""Paired window-policy evaluation. Use the same fire and inventory for each arm."""

from concurrent.futures import ProcessPoolExecutor
import argparse
import pandas as pd
from experiments import crossing_p5ac as base, short_p5ac as previous
from experiments.controls_p5ac import references
from experiments.train_p5ac import run
from src.planners.rl_dqn.window import WindowDispatch, WindowVehicle

LABEL = "5AC.7 Double-DQN"
OUT = base.OUT
KNOWN = (*base.KNOWN, *base.FRESH)
GUARDS = (*base.PILOT, *base.VALIDATION)
FRESH = range(780000, 780200)
TEST = OUT / "p5ac_window_test.csv"
CHECK = OUT / "p5ac_window_check.csv"
EVENTS = OUT / "p5ac_window_events.csv"


def profile(mixed):
    return dict(
        base.group.profile(mixed),
        pace5=4.85,
        span6=31,
        pace6=7.4,
        gate6=5.35,
        price3=1.35 if mixed else 0.92,
        tail3=0.6 if mixed else 0.72,
        delay3=10,
        long4=2,
        max4=32,
        credit3=55,
        team4=0.53,
        triple=3,
        prevent_convoy=True,
        relay6=0.52,
        space4=3 if mixed else 4,
    )


def evaluate(case):
    mixed = bool(case.incoming)
    data, _ = run(
        case,
        profile(mixed),
        base.group.models() if mixed else base.group.frozen(),
        dispatcher=WindowDispatch,
        vehicle=WindowVehicle,
    )
    data["metrics"]["policy"] = LABEL
    return data


def trial(seed):
    fresh = seed in FRESH
    rows = references(seed)[0] if fresh else []
    case = base.group.make_case(seed)
    events = []
    for mixed in (True, False):
        if not mixed:
            case.incoming = {}
        if fresh:
            rows.append(base.audit(case, base.evaluate(case))[0])
        row, moves = base.audit(case, evaluate(case))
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
                        if r["policy"] == LABEL and any(r[k] for k in previous.FAULTS)
                    ],
                    flush=True,
                )
    df = pd.DataFrame(rows)
    df.to_csv(dest, index=False)
    print(df.groupby("policy")[previous.MEASURES].sum().to_string())
    previous.check_safety(df[df.policy == LABEL])
    if dest == TEST:
        pd.DataFrame(events).to_csv(EVENTS, index=False)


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

        export(TEST, FRESH, LABEL, evaluate, base.group.ROOT / "docs/window-runs.js")
