"""Matched 5AC.4 experiment. Keep development, ablation, and unseen seeds separate."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import pandas as pd

from experiments import packing_p5ac as old
from experiments.train_groups_p5ac import LABEL, ROOT, settings, make_case, rollout, initial, models
from experiments.controls_p5ac import references, DEV, HOLDOUT, STRESS
from experiments.run_p5ac import verify, review

PILOT = range(730000, 730200)
KNOWN = (*DEV, *STRESS, *HOLDOUT, *old.previous.FRESH, *old.PILOT, *old.FRESH, *PILOT)
FRESH = range(740000, 740200)
OUT = ROOT / "results"
SAFETY = OUT / "p5ac_group_check.csv"
TEST = OUT / "p5ac_group_test.csv"
EVENTS = OUT / "p5ac_group_events.csv"
ABLATION = OUT / "p5ac_group_ablation.csv"
FROZEN = "5AC.4 frozen"


@lru_cache
def frozen():
    return initial()


def profile(mixed):
    return dict(
        settings(mixed),
        flank=True,
        span=27,
        price3=1.17 if mixed else 0.86,
        credit3=46,
        tail3=0.61,
        team4=0.42,
        danger4=3,
        space4=4 if mixed else 3,
        common4=4,
        crowd4=1.6 if mixed else 0,
    )


def candidate(c):
    return rollout(c, profile(bool(c.incoming)), models())[0]


def trial(seed):
    fresh = seed in FRESH
    rows = references(seed)[0] if fresh else []
    c = make_case(seed)
    events, ablation = [], []
    for mixed in (True, False):
        if not mixed:
            c.incoming = {}
        if fresh:
            rows.append(old.candidate(c)["metrics"])
        data = candidate(c)
        row = dict(data["metrics"])
        safety = verify(c, data)
        for key in ("conflicts", "swaps"):
            row[key] = safety[key]
        moves = review(data)[1]
        row.update(
            transfers=len(moves),
            fulfilled=sum(m["delivered"] > 0 for m in moves),
            recovered=sum(m["delivered"] for m in moves),
        )
        rows.append(row)
        if fresh:
            events.extend(dict(move, policy=LABEL) for move in moves)
            control = rollout(c, profile(mixed), frozen())[0]
            ablation.extend([data["metrics"], dict(control["metrics"], policy=FROZEN)])
    return rows, events, ablation


def generate(seeds, output):
    rows, events, ablation = [], [], []
    with ProcessPoolExecutor(8) as pool:
        for i, (batch, logs, ab) in enumerate(pool.map(trial, seeds), 1):
            rows.extend(batch)
            events.extend(logs)
            ablation.extend(ab)
            if i % 25 == 0:
                print(output.name, i, flush=True)
    df = pd.DataFrame(rows)
    assert len(df) == len(seeds) * 2 * (5 if output == TEST else 1)
    assert not df.duplicated(["seed", "mixed", "policy"]).any()
    assert df.groupby("seed")[["distance", "blasts", "chain"]].nunique().eq(1).all().all()
    df.to_csv(output, index=False)
    if output == TEST:
        pd.DataFrame(events).to_csv(EVENTS, index=False)
        ab = pd.DataFrame(ablation)
        ab.to_csv(ABLATION, index=False)
        print(ab.groupby("policy")[old.FEATURES].sum().to_string())
    print(df.groupby("policy")[old.FEATURES].sum().to_string(), flush=True)
    bad = df[
        (df.policy == LABEL)
        & df[["unfinished", "zero", "burned", "conflicts", "swaps"]].gt(0).any(axis=1)
    ]
    if len(bad):
        print(bad[["seed", "mixed", "unfinished", "burned", "zero", "conflicts", "swaps"]])
        raise RuntimeError("Review failed trips before releasing the policy")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("phase", choices=("check", "test", "all"))
    phase = ap.parse_args().phase
    if phase in ("check", "all"):
        generate(KNOWN, SAFETY)
    if phase in ("test", "all"):
        generate(FRESH, TEST)
