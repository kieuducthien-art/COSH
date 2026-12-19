"""Replay 5AC.25 against identical 5AC.24R warehouses, using the frozen .24 networks."""

from functools import lru_cache
from concurrent.futures import ProcessPoolExecutor
import pandas as pd
from experiments import guard_tour_value_p5ac as previous
from src.planners.rl_dqn.remaining_trip import CourierPricing, RemainingTrip

study = previous.study
fit = previous.fit
base = previous.base
LABEL = "5AC.25 Double-DQN"


def path(tag):
    return base.OUT / f"p5ac_remaining_{tag}.csv"


@lru_cache
def vehicle(cls, pace):
    return type("Courier", (RemainingTrip, previous.vehicle(cls, pace)), {})


@lru_cache
def prices(p):
    return tuple(type("Offer", (CourierPricing, cls), {}) for cls in previous.prices(p))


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
    study.check_split()
    rows = []
    with ProcessPoolExecutor(8) as pool:
        for i, batch in enumerate(pool.map(run, study.DEV), 1):
            rows.extend(batch)
            if i % 240 == 0:
                d = pd.DataFrame(rows)
                print(
                    i,
                    d.groupby("mixed")[
                        [
                            "delivered",
                            "fills",
                            "empty_returns",
                            "mana_used",
                            "burned",
                            "zero",
                            "conflicts",
                            "transfers",
                            "fulfilled",
                        ]
                    ]
                    .sum()
                    .to_string(),
                    flush=True,
                )
                print(d.loc[d.burned.gt(0), ["seed", "mixed"]].to_dict("records"), flush=True)
                d.to_csv(path("dev"), index=False)


if __name__ == "__main__":
    replay()
