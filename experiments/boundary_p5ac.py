"""Follow the edge of the warehouse when it gives the fleet another return path."""

from concurrent.futures import ProcessPoolExecutor
import argparse

import pandas as pd
from experiments import lane_p5ac as lane, crossing_p5ac as base, short_p5ac as previous
from experiments.controls_p5ac import references
from experiments.train_p5ac import run
from src.core.heuristics import manhattan
from src.planners.rl_dqn.boundary import (
    InitialBoundary,
    BoundaryVehicle,
    BoundaryDispatch,
    DockReturn,
    PickReturn,
    WindowReturn,
)

LABEL = "5AC.9 Double-DQN"
OUT = lane.OUT
PILOT = range(810000, 810200)
KNOWN = (*lane.KNOWN, *lane.FRESH, *PILOT)
GUARDS = lane.GUARDS
FRESH = range(820000, 820400)
EXTERNAL = range(830000, 830200)
ARCHIVE = OUT / "p5ac_boundary_external.csv"
ARCHIVE_EVENTS = OUT / "p5ac_boundary_external_events.csv"
RETEST = OUT / "p5ac_boundary_retest.csv"
RETEST_EVENTS = OUT / "p5ac_boundary_retest_events.csv"
PILOT_FILE = OUT / "p5ac_boundary_pilot.csv"
CHECK = OUT / "p5ac_boundary_check.csv"
BLIND = OUT / "p5ac_boundary_blind.csv"
TEST = OUT / "p5ac_boundary_test.csv"
EVENTS = OUT / "p5ac_boundary_events.csv"


def profile(mixed):
    return dict(
        lane.profile(mixed),
        reach9=30,
        gate9=6.1,
        pace9=9,
        tail3=0.64 if mixed else 0.82,
        price3=1.22 if mixed else 0.85,
        long4=0,
        credit3=60,
        cut8=2,
        cheap8=1.65,
        team4=0.36,
        space4=2,
        risk3=1.5,
        hot4=3,
        fbonus=0.25,
        bbonus=2,
        early4=0.18,
        flank9=5.45,
        stop9=19,
        solo9=0.89,
        deep9=0.33,
        fast8=30,
    )


def use_boundary(case):
    """Decide once, before launch. Only use the initial alarm and marked stock."""
    (origin,) = case.frame(0)
    return all(y > 4 and manhattan((y, x), origin) > 5 for y, x in case.goods)


def evaluate(case, *, pilot=False, pre_review=False):
    mixed = bool(case.incoming)

    def adjust(settings):
        # Preference in the dispatch bid only. The environment always pays 20 per fill.
        if pre_review:
            settings = dict(settings, pre_review=True)
        if mixed and not pilot:
            return dict(settings, credit3=settings["credit3"] + 3)
        return settings

    if pilot and not use_boundary(case):
        data = lane.evaluate(case)
    elif use_boundary(case):
        data, _ = run(
            case,
            adjust(profile(mixed)),
            lane.training.models(),
            dispatcher=BoundaryDispatch,
            vehicle=InitialBoundary if pilot else BoundaryVehicle,
        )
    elif mixed and not base.exposed(case):
        data, _ = run(
            case,
            adjust(lane.prior.profile(mixed)),
            base.group.models(),
            dispatcher=lane.prior.WindowDispatch,
            vehicle=WindowReturn,
        )
    else:
        data, _ = run(
            case,
            adjust(lane.profile(mixed)),
            lane.training.models(),
            dispatcher=lane.LaneDispatch,
            vehicle=DockReturn if mixed else PickReturn,
        )
    data["metrics"]["policy"] = LABEL
    return data


def trial(seed):
    fresh = seed in FRESH or seed in EXTERNAL
    rows = references(seed)[0] if fresh else []
    case = base.group.make_case(seed)
    events = []
    for mixed in (True, False):
        if not mixed:
            case.incoming = {}
        if fresh:
            rows.append(base.audit(case, lane.evaluate(case))[0])
        row, moves = base.audit(case, evaluate(case))
        row["boundary"] = use_boundary(case)
        events.extend(moves)
        rows.append(row)
    return rows, events


def generate(seeds, dest):
    rows, events = [], []
    with ProcessPoolExecutor(8) as pool:
        for i, (batch, moves) in enumerate(pool.map(trial, seeds), 1):
            rows.extend(batch)
            events.extend(moves)
            if i % 200 == 0:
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
    if dest in (TEST, RETEST):
        pd.DataFrame(events).to_csv(EVENTS if dest == TEST else RETEST_EVENTS, index=False)


def incident():
    """Publish a before/after replay checked against both archived ledgers."""
    from experiments.replay_cadence_p5ac import ROOT, make_case, replay
    import json

    label = LABEL.split()[0]
    seed, scene = replay(810136, evaluate, label, pilot=True)
    for filename, name in [(PILOT_FILE, label + "-pilot"), (CHECK, label)]:
        expected = pd.read_csv(filename).set_index(["seed", "mixed", "policy"])
        for mode, mixed in [("pick", False), ("mixed", True)]:
            row = expected.loc[(seed, mixed, LABEL)]
            if any(abs(row[k] - v) > 1e-6 for k, v in scene[mode][name]["results"].items()):
                raise ValueError("Incident replay differs from the archived shift")
    payload = dict(shelves=sorted(make_case(seed).layout.floor.shelves), runs={seed: scene})
    (ROOT / "docs/boundary-incident.js").write_text(
        "const cadenceRuns = "
        + json.dumps(payload, allow_nan=False, separators=(",", ":"))
        + ";\n",
        encoding="utf8",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("phase", choices=["check", "test", "replay", "incident", "retest"])
    phase = parser.parse_args().phase
    if phase == "check":
        generate((*KNOWN, *GUARDS), CHECK)
    elif phase == "incident":
        incident()
    elif phase == "retest":
        generate(EXTERNAL, RETEST)
    elif phase == "test":
        generate(FRESH, TEST)
    else:
        from experiments.replay_cadence_p5ac import export

        export(RETEST, EXTERNAL, LABEL, evaluate, base.group.ROOT / "docs/boundary-runs.js")
