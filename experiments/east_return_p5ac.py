"""5AC.16 matched experiments. A warehouse always runs both order modes."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import partial

import pandas as pd

from experiments import return_window_p5ac as previous
from experiments import train_window_p5ac as training
from experiments.controls_p5ac import references
from experiments.crossing_p5ac import audit
from experiments.short_p5ac import FAULTS, MEASURES
from src.planners.rl_dqn.east_return import (
    EastAuction,
    EastReturn,
    NarrowReturn,
    ScreenedDock,
    ScreenedEast,
    ScreenedNarrow,
)
from src.planners.rl_dqn.horizon import corner, manhattan

LABEL = "5AC.16 Double-DQN"
OUT = previous.OUT
KNOWN = (*previous.KNOWN, *previous.FRESH)
FIRST = range(923000, 923120)
SECOND = range(933000, 933120)
THIRD = range(943000, 943120)
FOURTH = range(953000, 953120)
FRESH = range(963000, 963120)
GROUPS = {
    "pilot": KNOWN,
    "broad": KNOWN,
    "first": FIRST,
    "retest": FIRST,
    "second": SECOND,
    "limited": (*KNOWN, *FIRST, *SECOND),
    "third": THIRD,
    "strict": (*KNOWN, *FIRST, *SECOND, *THIRD),
    "flex": (*KNOWN, *FIRST, *SECOND, *THIRD),
    "fourth": FOURTH,
    "parallel": FOURTH,
    "release": (*KNOWN, *FIRST, *SECOND, *THIRD, *FOURTH),
    "fresh": FRESH,
}


def use_east(origin, dock, initial_gap, compact):
    """Do not open a second route in narrow or exposed corners."""
    y, x = origin
    east = dock[1] - x
    return not compact and east >= 9 and (y >= 6 or (east >= 11 and initial_gap >= 7))


def evaluate(
    c,
    *,
    pilot=False,
    original=False,
    broad=False,
    limited=False,
    screen="local",
    dock_types=(ScreenedNarrow, ScreenedDock),
):
    m = bool(c.incoming)
    cfg = training.settings(m)
    cfg["screen"] = screen
    (pt,) = c.frame(0)
    cfg.update(
        initial_gap=min(manhattan(pt, s) for s in c.goods),
        choke=any(y <= 2 and c.layout.floor.exit[1] - x <= 4 for y, x in c.goods),
        compact=corner(c),
    )
    if cfg["compact"]:
        cfg.update(pace15=4.3, max15=17)
    if not pilot and not use_east(pt, c.layout.floor.exit, cfg["initial_gap"], cfg["compact"]):
        # A northern rack at risk of ignition can divert the return route
        # into the same narrow eastern aisle as the southbound vehicle.
        exposed = cfg["initial_gap"] <= 7 and any(y <= 4 for y, x in c.goods)
        if not (original or broad or limited):
            data, _ = training.run(
                c,
                cfg,
                training.models(),
                vehicle=dock_types[0] if exposed else dock_types[1],
                dispatcher=training.WindowDispatch,
            )
        elif original or not (broad or exposed):
            data = previous.evaluate(c)
        else:
            data, _ = training.run(
                c, cfg, training.models(), vehicle=NarrowReturn, dispatcher=training.WindowDispatch
            )
        data["metrics"]["policy"] = LABEL
        return data
    price = 1.34 if m else 1.08
    cfg.update(
        price3=price,
        tail3=0.94 if m else 0.64,
        credit3=price * 46,
        pace16=5.35,
        gain16=3,
        max4=40,
        delay3=8,
        team4=0.82 if m else 0.51,
        saving3=11,
    )
    data, _ = training.run(
        c,
        cfg,
        training.models(),
        vehicle=EastReturn if (pilot or limited or original or broad) else ScreenedEast,
        dispatcher=EastAuction,
    )
    data["metrics"]["policy"] = LABEL
    return data


def simulate(seed, *, group):
    rows = []
    moves = []
    case = training.make_case(seed)
    for mixed in (True, False):
        if not mixed:
            case.incoming = {}
        row, events = audit(
            case,
            evaluate(
                case,
                pilot=group == "pilot",
                screen="strict"
                if group in ("strict", "fourth")
                else "flex"
                if group in ("flex", "parallel")
                else "local",
                limited=group in ("limited", "third"),
                original=group == "first",
                broad=group in ("broad", "second", "retest"),
            ),
        )
        rows.append(row)
        moves.extend(events)
        if group in ("first", "second", "third", "parallel", "fourth", "fresh"):
            rows.append(audit(case, previous.evaluate(case))[0])
    if group in ("first", "second", "third", "parallel", "fourth", "fresh"):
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
            if i % 120 == 0:
                df = pd.DataFrame(rows)
                print(i, df.groupby("policy")[MEASURES[:6]].sum().to_string(), flush=True)
                print(
                    df[(df.policy == LABEL) & df[FAULTS].gt(0).any(axis=1)][
                        ["seed", "mixed"]
                    ].values.tolist(),
                    flush=True,
                )
    pd.DataFrame(rows).to_csv(OUT / f"p5ac_east_{group}.csv", index=False)
    pd.DataFrame(events).to_csv(OUT / f"p5ac_east_{group}_events.csv", index=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("groups", choices=list(GROUPS), nargs="+")
    for group in parser.parse_args().groups:
        generate(group)
