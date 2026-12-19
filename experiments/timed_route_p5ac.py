"""5AC.27. Price additional work inside a timed return window."""

from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import pandas as pd
from experiments import deadline_quote_p5ac as prior
from src.planners.rl_dqn.timed_route import TimedPrice, TimedRoute

LABEL = "5AC.27 Double-DQN"
SEEDS = prior.SEEDS
fit = prior.trial.fit


def path(tag):
    return prior.trial.prior.trial.base.OUT / f"p5ac_timed_{tag}.csv"


@lru_cache
def vehicle(cls, pace):
    return type("TimedVehicle", (TimedRoute, prior.vehicle(cls, pace)), {})


@lru_cache
def prices(p):
    return tuple(type("GuardedPrice", (TimedPrice, cls), {}) for cls in prior.trial.prices(p))


def evaluate(c):
    p = fit.trial.MIXED if c.incoming else fit.trial.PICK
    d, _ = fit.warm.warm.source.rollout(
        c,
        fit.models(),
        reserve="local",
        guard=lambda cls: vehicle(cls, p.pace),
        dispatchers=prices(p),
    )
    d["metrics"]["policy"] = LABEL
    return d


def run(seed):
    return fit.trial.run(seed, evaluate)


def replay():
    prior.study.check()
    rows = []
    with ProcessPoolExecutor(8) as pool:
        for i, batch in enumerate(pool.map(run, SEEDS), 1):
            rows.extend(batch)
            if i % 240 == 0:
                d = pd.DataFrame(rows)
                print(
                    i,
                    d[
                        [
                            "delivered",
                            "fills",
                            "empty_returns",
                            "mana_used",
                            "burned",
                            "zero",
                            "conflicts",
                            "midpoint_conflicts",
                            "swaps",
                            "unfinished",
                        ]
                    ]
                    .sum()
                    .to_dict(),
                    flush=True,
                )
                print(d[d.burned > 0][["seed", "mixed"]].to_dict("records"), flush=True)
                d.to_csv(path("dev"), index=False)


if __name__ == "__main__":
    replay()
