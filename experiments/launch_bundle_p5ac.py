"""Evaluate pick-only launch overrides on all known warehouses."""

from concurrent.futures import ProcessPoolExecutor
import pandas as pd
from experiments import publish_departures_p5ac as before
from src.planners.rl_dqn.launch_bundle import LaunchDock, LaunchEast

previous = before.trial
base = previous.base
KNOWN = (*previous.KNOWN, *before.FRESH)
LABEL = "5AC.20 Double-DQN"
DEV = base.DEV


def path(tag):
    return base.OUT / f"p5ac_launch_{tag}.csv"


def reference():
    d = pd.concat(
        [pd.read_csv(before.path(tag)) for tag in ("selected", "fresh")], ignore_index=True
    )
    return d[d.policy == previous.LABEL].copy()


def rollout(c):
    return base.training.rollout(
        c, base.training.models(), reserve="local", dispatchers=(LaunchDock, LaunchEast)
    )[0]


def one(seed):
    c = base.training.make_case(seed, False)
    row = base.audit(c, rollout(c))[0]
    row["policy"] = LABEL
    return row


def check():
    ref = reference()
    rows = []
    with ProcessPoolExecutor(8) as pool:
        for i, row in enumerate(pool.map(one, KNOWN), 1):
            rows.append(row)
            if i % 240 == 0 or i == len(KNOWN):
                d = pd.DataFrame(rows)
                print(
                    i,
                    d[base.MEASURES[:6]].sum().tolist(),
                    d[d[base.FAULTS + ["depleted"]].gt(0).any(axis=1)].seed.tolist(),
                    flush=True,
                )
    current = pd.concat([d, ref[ref.mixed]], ignore_index=True)
    current["policy"] = LABEL
    current.sort_values(["seed", "mixed"]).to_csv(path("regression"), index=False)
    for group in (ref, current):
        print(group.groupby("mixed")[base.MEASURES].sum().to_string())


if __name__ == "__main__":
    check()
