"""Matched follow-up to the published 5AC trial. Keep the original split intact."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import pandas as pd

from experiments.train_p5ac import ROOT, run, make_case
from experiments.controls_p5ac import STRESS, HOLDOUT, DEV, references
from experiments.run_p5ac import review, verify
from experiments import cadence_p5ac as previous
from src.planners.rl_dqn.packing import PackingDispatch, PackingVehicle

PILOT = range(700000, 700100)
FRESH = range(710000, 710100)
LABEL = "5AC.3 Double-DQN"
OUT = ROOT / "results"
SAFETY = OUT / "p5ac_packing_check.csv"
TEST = OUT / "p5ac_packing_test.csv"
EVENTS = OUT / "p5ac_packing_events.csv"
FEATURES = [
    "delivered",
    "fills",
    "empty_returns",
    "mana_used",
    "burned",
    "zero",
    "unfinished",
    "total",
]


def settings(mixed):
    return dict(
        previous.settings(mixed),
        rate3=6.1,
        price3=1.02 if mixed else 0.94,
        tail3=0.69,
        credit3=40,
        solo3=16,
        risk3=1.5,
        fill3=22,
        reach_x=40,
        q_v2=0.16,
        couple3=6,
        depth3=0.33,
        saving3=8,
        thin3=3,
        bulk3=5,
        opp3=0.3,
        delay3=10,
    )


def candidate(c):
    data = run(c, settings(bool(c.incoming)), dispatcher=PackingDispatch, vehicle=PackingVehicle)[0]
    data["metrics"]["policy"] = LABEL
    return data


def trial(seed):
    fresh = seed in FRESH
    rows = references(seed)[0] if fresh else []
    events = []
    c = make_case(seed)
    for mixed in (True, False):
        if not mixed:
            c.incoming = {}
        if fresh:
            rows.append(dict(previous.candidate(c)["metrics"], policy=previous.LABEL))
        data = candidate(c)
        row = dict(data["metrics"], policy=LABEL)
        safety = verify(c, data)
        for key in ("conflicts", "swaps"):
            row[key] = safety[key]
        _, moves = review(data)
        row.update(
            transfers=len(moves),
            fulfilled=sum(m["delivered"] > 0 for m in moves),
            recovered=sum(m["delivered"] for m in moves),
        )
        events.extend(dict(move, policy=LABEL) for move in moves)
        rows.append(row)
    return rows, events


def generate(seeds, output):
    rows, events = [], []
    with ProcessPoolExecutor(8) as pool:
        for i, (batch, logs) in enumerate(pool.map(trial, seeds), 1):
            rows.extend(batch)
            events.extend(logs)
            if i % 25 == 0:
                print(output.name, i, flush=True)
    df = pd.DataFrame(rows)
    assert len(df) == len(seeds) * 2 * (5 if output == TEST else 1)
    assert not df.duplicated(["seed", "mixed", "policy"]).any()
    assert df.groupby("seed")[["distance", "blasts", "chain"]].nunique().eq(1).all().all()
    df.to_csv(output, index=False)
    if output == TEST:
        pd.DataFrame(events).to_csv(EVENTS, index=False)
    print(df.groupby("policy")[FEATURES].sum().to_string(), flush=True)
    x = df[df.policy == LABEL]
    print(
        x.loc[
            x[["unfinished", "zero", "burned", "conflicts", "swaps"]].gt(0).any(axis=1),
            ["seed", "mixed", "unfinished", "burned", "zero", "conflicts", "swaps"],
        ]
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("phase", choices=("check", "test", "all"))
    phase = ap.parse_args().phase
    if phase in ("check", "all"):
        generate([*DEV, *STRESS, *HOLDOUT, *previous.FRESH, *PILOT], SAFETY)
    if phase in ("test", "all"):
        generate(FRESH, TEST)
