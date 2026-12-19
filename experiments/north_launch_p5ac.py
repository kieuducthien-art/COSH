"""Protect the north crossing also when operating with the previous networks."""

from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import pandas as pd

from experiments import select_launch_p5ac as first
from src.planners.rl_dqn.departure import variants
from src.planners.rl_dqn.launch_bundle import (
    ServiceDock,
    ServiceEast,
    NorthReserve,
    exposed_crossing,
)
from src.planners.rl_dqn.peer_cost import PeerDispatch, EastPeerDispatch
from src.simulation.cascade import initial_case
from src.simulation.env_warehouse_fire import exit_distances

base = first.base
trial = first.trial
LABEL = first.LABEL
PILOT = range(1013000, 1013120)
KNOWN = (*first.KNOWN, *PILOT)


@lru_cache
def guarded(vehicle, focus=False):
    class Protected(NorthReserve, vehicle):
        top_only = focus

    return Protected


def focused(vehicle):
    return guarded(vehicle, True)


def options(c):
    if first.retain(c):
        nets = base.training.models()
        dispatchers = (
            variants() if trial.previous.use_screen(c) else (PeerDispatch, EastPeerDispatch)
        )
    else:
        nets = first.test.heads(bool(c.incoming))
        dispatchers = (ServiceDock, ServiceEast)
    return nets, dispatchers


def evaluate(c, *, broad=False):
    nets, dispatchers = options(c)
    d, _ = base.training.rollout(
        c, nets, reserve="local", dispatchers=dispatchers, guard=guarded if broad else focused
    )
    d["metrics"]["policy"] = LABEL
    return d


def affected(c, broad):
    (origin,) = c.frame(0)
    dock = c.layout.floor.exit
    home = exit_distances(c.layout.floor.grid, dock)
    return any(
        (broad or p[0] <= 3) and exposed_crossing(origin, p, home[p])
        for s in (*c.items, *c.incoming)
        if broad or abs(s[0] - dock[0]) + abs(s[1] - dock[1]) <= 42
        for p in c.layout.faces(s)
    )


def check(seed, *, broad):
    c = initial_case(seed)
    if not affected(c, broad):
        return []
    c = base.training.make_case(seed)
    rows = []
    for m in (True, False):
        if not m:
            c.incoming = {}
        if affected(c, broad):
            row, _ = base.audit(c, evaluate(c, broad=broad))
            rows.append(row)
    return rows


def before():
    init = pd.read_csv(trial.path("selected"))
    pilot = pd.read_csv(trial.path("pilot"))
    return pd.concat([init, pilot[pilot.policy == LABEL]], ignore_index=True)


def regression(broad):
    from functools import partial

    with ProcessPoolExecutor(8) as pool:
        rows = []
        for i, batch in enumerate(pool.map(partial(check, broad=broad), KNOWN), 1):
            rows.extend(batch)
            if i % 360 == 0:
                d = pd.DataFrame(rows)
                print(
                    i,
                    len(rows),
                    d[d[base.FAULTS + ["depleted"]].gt(0).any(axis=1)][
                        ["seed", "mixed"]
                    ].values.tolist(),
                    flush=True,
                )
    prior = before().set_index(["seed", "mixed"])
    revised = pd.DataFrame(rows).set_index(["seed", "mixed"])
    kept = prior.drop(index=revised.index)
    combined = (
        pd.concat([kept.assign(rechecked=False), revised.assign(rechecked=True)])
        .sort_index()
        .reset_index()
    )
    combined = combined.drop(columns=["retained"])
    if len(combined) != 2 * len(KNOWN) or combined.duplicated(["seed", "mixed"]).any():
        raise ValueError("Unmatched shifts")
    return combined


if __name__ == "__main__":
    import sys

    broad = "--broad" in sys.argv
    d = regression(broad)
    d.to_csv(trial.path("north" if broad else "focus"), index=False)
    for seeds in [first.KNOWN, PILOT, KNOWN]:
        x = d[d.seed.isin(seeds)]
        print(len(seeds), x[base.MEASURES].sum().to_dict(), x.minimum.min())
