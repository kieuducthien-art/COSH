"""Replay both modes after adding a late-extension guard. No forecast refitting."""

import pandas as pd
from concurrent.futures import ProcessPoolExecutor
from experiments import horizon_p5ac as h
from experiments.short_p5ac import KEY, FAULTS
from experiments.crossing_p5ac import audit

FINAL = h.OUT / "p5ac_horizon_recheck.csv"
EVENTS = h.OUT / "p5ac_horizon_recheck_events.csv"


CONVOY = h.OUT / "p5ac_horizon_convoy.csv"
CONVOY_EVENTS = h.OUT / "p5ac_horizon_convoy_events.csv"


def rerun(job):
    seed, forecasts, guard = job
    initial = h.initial_case(seed)
    allowed = h.eligible(initial)
    rows = []
    moves = []
    for mixed in (True, False):
        pred = [p for p in forecasts if p["mixed"] == mixed]
        arm = h.choose(pred, allowed)
        # Simulate every selected trajectory anew, even when it uses 5AC.12.
        scene = h.training.make_case(seed, mixed)
        data = h.branch(scene, arm, guarded=guard)
        row, events = audit(scene, data)
        rows.append(dict(row, policy=h.LABEL, version=arm, allowed="".join(sorted(allowed))))
        moves.extend(events)
    return rows, moves


def generate(convoy=False):
    frames = []
    groups = [(h.PRED, h.DEV), (h.TEST_PRED, h.FRESH)]
    if convoy:
        groups.append((h.CONFIRM_PRED, h.BLIND))
    for path, seeds in groups:
        df = pd.read_csv(path)
        if (
            set(df.seed) != set(seeds)
            or len(df) != len(seeds) * 12
            or df.duplicated([*KEY, "trial", "version"]).any()
        ):
            raise ValueError("Incomplete simulation forecasts")
        frames.append(df)
    predictions = pd.concat(frames, ignore_index=True)
    rows = []
    events = []
    jobs = [
        (s, g.to_dict("records"), "convoy" if convoy else True)
        for s, g in predictions.groupby("seed")
    ]
    with ProcessPoolExecutor(7) as pool:
        for i, (r, m) in enumerate(pool.map(rerun, jobs), 1):
            rows.extend(r)
            events.extend(m)
            if i % 60 == 0:
                print(i, flush=True)
    data = pd.DataFrame(rows)
    data.to_csv(CONVOY if convoy else FINAL, index=False)
    pd.DataFrame(events).to_csv(CONVOY_EVENTS if convoy else EVENTS, index=False)
    print(
        data.groupby([data.seed.isin(h.DEV), "mixed"])[
            ["delivered", "fills", "empty_returns", "mana_used", "burned", "zero"]
        ]
        .sum()
        .to_string()
    )
    print(data[data[FAULTS].gt(0).any(axis=1)][KEY + FAULTS])


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--convoy", action="store_true")
    generate(parser.parse_args().convoy)
