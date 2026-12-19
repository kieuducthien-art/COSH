"""5AC.26. Reuse frozen Double-DQN networks with time-aware allocation."""

from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import pandas as pd
from experiments import east_remaining_p5ac as prior
from src.planners.rl_dqn.rolling_return import travel_ticks, straight
from src.planners.rl_dqn.fleet_quote import (
    FleetQuote,
    blocked_west,
    closing_east,
    exposed_east,
    opportunity,
)

fit = prior.trial.fit
LABEL = "5AC.26 Double-DQN"
SEEDS = prior.SEEDS


def path(name):
    return prior.trial.base.OUT / f"p5ac_quote_{name}.csv"


class Corridor(prior.EastMargin):
    def on_return(self, a):
        return super().on_return(a) or (
            a.slot in self.case.items
            and self.margins[a.slot] >= 2
            and self.door >= 9
            and a.fire >= 4
            and self.tick <= 33
            and a.steps + a.lift + a.home - self.home[self.position] <= min(21, a.value * 0.65)
        )

    def actions(self, claimed=()):
        cfg = self.plan_config
        if self.mode == "queue" and not self.case.incoming and self.tick <= 5:
            self.plan_config = dict(cfg, launch_v=0, price_v=0.52)
        try:
            return super().actions(claimed)
        finally:
            self.plan_config = cfg

    def margin(self, face, lift):
        slack = super().margin(face, lift)
        if (
            slack < 2
            and self.goal
            and self.goal.slot
            and self.goal.face == face
            and self.top <= 3
            and self.gap <= 7
        ):
            # Re-evaluate the additional .25T veto only, retaining the .25S checks.
            earlier = super(prior.EastMargin, self).margin(face, lift)
            if earlier >= 2 and not exposed_east(self, face):
                slack = earlier
        if slack < 2:
            remaining = opportunity(self, face, lift)
            if remaining >= (0.5 if self.home[face] <= 14 and self.door >= 8 else 1.4):
                slack = max(2, remaining)
        # When both borders are closing, check the time to pass the fire column.
        if (
            slack >= 2
            and self.gap <= 2
            and self.top <= 5
            and self.tick >= 10
            and self.home[face] >= 20
            and face[1] < self.origin[1]
            and self.origin[0] - self.top >= 4
        ):
            travel = len(straight(self.grid, self.position, face, self.heading)[2])
            eta = (
                travel_ticks(travel)
                + lift
                + travel_ticks(self.home[face])
                - travel_ticks(max(0, self.gap - 1))
            )
            if eta + 3 >= 3.6 * self.top:
                return -1000
        if slack >= 2 and (blocked_west(self, face, lift) or closing_east(self, face, lift)):
            return -1000
        return slack


@lru_cache
def vehicle(cls, pace):
    return type("Route", (Corridor, prior.monitor.vehicle(cls, pace)), {})


@lru_cache
def prices(p):
    return tuple(type("Price", (FleetQuote, cls), {}) for cls in prior.trial.prices(p))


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
    prior.final.check()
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
