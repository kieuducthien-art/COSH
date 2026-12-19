"""5AC.25R. Guard the northern return lane before taking a second pickup."""

from functools import lru_cache
from concurrent.futures import ProcessPoolExecutor
import pandas as pd
from experiments import publish_remaining_p5ac as bench
from src.planners.rl_dqn.rolling_return import straight, travel_ticks

trial = bench.trial
study = trial.study
LABEL = "5AC.25R Double-DQN"
path = bench.path


def north_reserve(origin, face, top, remaining, edge):
    if face[1] >= origin[1] or top > 6:
        return True
    # Allow four ticks for a queue before crossing the front.
    return remaining + 4 - travel_ticks(max(0, edge - 2)) <= 4.2 * top


class North:
    def margin(self, face, lift):
        old = super().margin(face, lift)
        if (
            old < 2
            or not self.value
            or self.tick < 12
            or (self.goal and self.goal.slot and self.goal.face == face)
        ):
            return old
        if self.home[face] <= self.home[self.position] + 2 or self.home[face] < 18:
            return old
        work = travel_ticks(len(straight(self.grid, self.position, face, self.heading)[2])) + lift
        remaining = work + travel_ticks(self.home[face])
        if not north_reserve(self.origin, face, self.top, remaining, self.gap):
            return -1000
        return old


class Frugal:
    def adjust_bids(self, r, actions, est, x, bids, distance):
        z = super().adjust_bids(r, actions, est, x, bids, distance)
        if r.mode != "queue" or not r.case.incoming:
            return z
        wait = next((z[i] for i, a in enumerate(actions) if not a.slot), 0.0)
        for i, a in enumerate(actions):
            if a.slot not in r.case.incoming or r.plans[a.slot].tail:
                continue
            cost = r.costs[a.slot][1] - r.costs[None][1]
            if cost >= 38 and x[i, 260] > 0.07:
                z[i] = min(z[i], wait - 1)
        return z


@lru_cache
def vehicle(cls, pace):
    return type("NorthGuard", (North, trial.vehicle(cls, pace)), {})


@lru_cache
def prices(p):
    return tuple(type("FrugalBid", (Frugal, cls), {}) for cls in trial.prices(p))


def evaluate(c):
    fit = trial.fit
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
    return trial.fit.trial.run(seed, evaluate)


def retest():
    bench.check()
    rows = []
    with ProcessPoolExecutor(8) as pool:
        for i, batch in enumerate(pool.map(run, (*bench.FRESH, *study.DEV)), 1):
            rows.extend(batch)
            if i % 240 == 0:
                d = pd.DataFrame(rows)
                print(
                    i,
                    d.groupby(d.seed.isin(bench.FRESH))[
                        [
                            "delivered",
                            "fills",
                            "mana_used",
                            "empty_returns",
                            "burned",
                            "zero",
                            "conflicts",
                        ]
                    ]
                    .sum()
                    .to_string(),
                    flush=True,
                )
                print(d[d.burned.gt(0)].seed.tolist(), flush=True)
                d.to_csv(path("retest"), index=False)


if __name__ == "__main__":
    retest()
