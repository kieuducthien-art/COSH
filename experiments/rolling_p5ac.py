"""Replay the rolling return planner with frozen 5AC.22 networks on matched scenes."""

from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import pandas as pd

from experiments import clearance_p5ac as warm
from experiments import publish_clearance_p5ac as prior
from src.planners.rl_dqn.rolling_return import Price, RollingReturn, dispatchers

base = warm.base
baseline = prior.amended
LABEL = "5AC.23 Double-DQN"
DEVELOPMENT = prior.FRESH
REVIEW = (*prior.trial.PILOT, *prior.trial.REVIEW, *prior.trial.DELAY)
KNOWN = (*prior.trial.KNOWN, *DEVELOPMENT)
MIXED = Price(6.9, 0.79, 62, 1.23, 0.62, 6, 0.84)
PICK = Price(7.0, 0.81, 62, 1.23, 0.62, 6, 0.81, True)


def path(tag):
    return base.OUT / f"p5ac_rolling_{tag}.csv"


@lru_cache
def vehicle(cls, pace):
    class Robot(RollingReturn, warm.OuterLane, cls):
        pass

    Robot.pace = pace
    return Robot


def simulate(c, guard=vehicle, pricing=dispatchers):
    p = MIXED if c.incoming else PICK
    d, _ = warm.fit.warm.source.rollout(
        c,
        warm.fit.models(),
        reserve="local",
        guard=lambda cls: guard(cls, p.pace),
        dispatchers=pricing(p),
    )
    d["metrics"]["policy"] = LABEL
    return d


def evaluate(c):
    return simulate(c)


def run(seed, controller=evaluate):
    c = base.training.make_case(seed)
    rows = []
    for mixed in (True, False):
        if not mixed:
            c.incoming = {}
        rows.append(base.audit(c, controller(c))[0])
    return rows


def study(seeds, tag, simulate=run):
    rows = []
    with ProcessPoolExecutor(8) as pool:
        for i, batch in enumerate(pool.map(simulate, seeds), 1):
            rows.extend(batch)
            if i % 240 == 0 or i == len(seeds):
                table = pd.DataFrame(rows)
                print(i, flush=True)
                warm.fit.limited.expanded.report(table)
                table.to_csv(path(tag), index=False)
    return table


if __name__ == "__main__":
    study((*DEVELOPMENT, *REVIEW), "admission")
