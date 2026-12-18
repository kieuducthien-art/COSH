"""Matched regression for the 220-feature escape controller. Keep safety-only warehouses separate."""

from concurrent.futures import ProcessPoolExecutor
from src.core.heuristics import manhattan
import pandas as pd
from experiments import train_escape_p5ac as training, boundary_p5ac as prior
from experiments.short_p5ac import FAULTS, MEASURES
from src.planners.rl_dqn.escape import EscapeDispatch, GuardedEscape, CrossingEscape

LABEL = training.LABEL
MATCHED = (*prior.EXTERNAL, *prior.FRESH, *prior.KNOWN)
GUARDS = prior.GUARDS
CHECK = prior.OUT / "p5ac_escape_retest.csv"
EVENTS = prior.OUT / "p5ac_escape_retest_events.csv"


def profile(mixed):
    cfg = training.settings(mixed)
    return dict(
        cfg,
        credit3=72,
        price3=1.29 if mixed else 0.94,
        cheap8=5.5,
        solo9=1.1,
        tail3=0.65 if mixed else 0.50,
        extra10=3 if mixed else 6,
        team4=0.62,
        fast8=46,
        q_v2=0.20,
    )


def use_prior(case, *, initial=False):
    """Choose the dispatch policy once, before any robot leaves the dock."""
    (origin,) = case.frame(0)
    dock = case.layout.floor.exit
    exposed = any(y <= 4 and dock[1] - x <= 8 for y, x in case.goods)
    if not case.incoming:
        return exposed or dock[1] - origin[1] <= 6
    if not initial and origin[0] <= 6 and min(manhattan(origin, p) for p in case.goods) <= 5:
        return True
    # A launch can carry one carton. Three short jobs can already occupy a full team.
    # With a volatile corner, require two short options before testing a new route.
    close = sum(manhattan(dock, s[:2]) <= 13 for s in case.incoming)
    if exposed:
        return close < 2
    return close == 0 or close >= 3


def evaluate(case, *, pilot=False, initial=False):
    if not pilot and use_prior(case, initial=initial):
        data = prior.evaluate(case)
        data["metrics"]["policy"] = LABEL
        return data
    cfg = profile(bool(case.incoming))
    data, _ = training.run(
        case,
        cfg,
        training.models(),
        dispatcher=EscapeDispatch,
        vehicle=GuardedEscape if pilot or case.incoming else CrossingEscape,
    )
    data["metrics"]["policy"] = LABEL
    return data


def trial(seed, pilot=False):
    case = training.make_case(seed)
    rows, events = [], []
    for mixed in (True, False):
        if not mixed:
            case.incoming = {}
        row, moves = prior.base.audit(case, evaluate(case, pilot=pilot))
        row["fallback"] = not pilot and use_prior(case)
        rows.append(row)
        events.extend(moves)
    return rows, events


def generate(seeds, dest, ledger, pilot=False):
    from functools import partial

    rows, events = [], []
    with ProcessPoolExecutor(10) as pool:
        for i, (part, moves) in enumerate(pool.map(partial(trial, pilot=pilot), seeds), 1):
            rows.extend(part)
            events.extend(moves)
            if i % 200 == 0 or i == len(seeds):
                frame = pd.DataFrame(rows)
                print(
                    i,
                    frame[MEASURES[:6]].sum().tolist(),
                    [(r["seed"], r["mixed"]) for r in rows if any(r[k] for k in FAULTS)],
                    flush=True,
                )
                frame.to_csv(dest, index=False)
                pd.DataFrame(events).to_csv(ledger, index=False)
    return frame


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--pilot", action="store_true")
    if parser.parse_args().pilot:
        generate(
            (*MATCHED, *GUARDS),
            prior.OUT / "p5ac_escape_pilot.csv",
            prior.OUT / "p5ac_escape_pilot_events.csv",
            True,
        )
        raise SystemExit()
    result = generate((*MATCHED, *GUARDS), CHECK, EVENTS)
    print(result[result.seed.isin(MATCHED)].groupby("mixed")[MEASURES].sum().to_string())
    prior.previous.check_safety(result)
