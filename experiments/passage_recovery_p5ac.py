"""Repeat the 5AC.20 warehouse pairs with an extra path-based eligibility check."""

from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import pandas as pd
from experiments import publish_launch_p5ac as prior
from src.planners.rl_dqn.passage_recovery import PassageRecovery, RecoveryDock, RecoveryEast

before = prior.trial
base = before.base
KNOWN = (*before.KNOWN, *prior.FRESH)
DEV = before.first.DEV
LABEL = "5AC.21 Double-DQN"


def path(tag):
    return base.OUT / f"p5ac_recovery_{tag}.csv"


@lru_cache
def guarded(cls):
    class Vehicle(PassageRecovery, before.focused(cls)):
        pass

    return Vehicle


def evaluate(c, *, guard=guarded, dispatchers=(RecoveryDock, RecoveryEast)):
    nets = before.first.test.heads(bool(c.incoming))
    d, _ = base.training.rollout(c, nets, reserve="local", dispatchers=dispatchers, guard=guard)
    d["metrics"]["policy"] = LABEL
    return d


def run(seed):
    c = base.training.make_case(seed)
    rows = []
    for mixed in (True, False):
        if not mixed:
            c.incoming = {}
        rows.append(base.audit(c, evaluate(c))[0])
    return rows


def report(df):
    cols = [
        "delivered",
        "fills",
        "empty_returns",
        "mana_used",
        "departures",
        "burned",
        "zero",
        "conflicts",
        "transfers",
        "fulfilled",
    ]
    print(df.groupby("mixed")[cols].sum().to_string(), flush=True)
    print(
        df[df[base.FAULTS + ["depleted"]].gt(0).any(axis=1)][["seed", "mixed"]].values.tolist(),
        flush=True,
    )


if __name__ == "__main__":
    rows = []
    with ProcessPoolExecutor(7) as pool:
        for i, batch in enumerate(pool.map(run, KNOWN), 1):
            rows.extend(batch)
            if i % 240 == 0 or i == len(KNOWN):
                print(i, flush=True)
                table = pd.DataFrame(rows)
                report(table)
                table.to_csv(path("expanded"), index=False)
