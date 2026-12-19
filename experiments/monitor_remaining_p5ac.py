"""5AC.25S. Estimate a shelf crossing from the measured rate of approach."""

from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import pandas as pd
from experiments import verify_remaining_p5ac as validation
from src.planners.rl_dqn.rolling_return import straight, travel_ticks

revised = validation.revised
trial = revised.trial
path = trial.path
LABEL = "5AC.25S Double-DQN"
RETEST = (*validation.BLIND, *validation.bench.FRESH, *trial.study.DEV)


def crossing_open(origin_gap, current_gap, tick, edge, eta):
    """Estimate time until the cluster seals a perimeter lane. Leave two ticks to yield."""
    advance = origin_gap - current_gap
    if advance < 3 or current_gap > 5 or tick > 3 * advance or edge > 5:
        return True
    pace = max(1, tick / advance)
    return eta + 2 < pace * (current_gap - 1) + 3 * max(0, edge - 3)


class Monitor:
    def margin(self, face, lift):
        old = super().margin(face, lift)
        if old < 2 or self.rack_gap > 5 or self.tick < 3:
            return old
        initial = self.plan_config["initial_gap"]
        if initial - self.rack_gap < 3:
            return old
        walk = len(straight(self.grid, self.position, face, self.heading)[2])
        end = travel_ticks(walk) + lift + travel_ticks(self.home[face])
        for y, x in self.case.goods:
            west = self.exit[1] - x
            if face[1] < x and not crossing_open(
                initial, self.rack_gap, self.tick, y, end - travel_ticks(max(0, west - 2))
            ):
                return -1000
            if face[0] > y and not crossing_open(
                initial, self.rack_gap, self.tick, west, end - travel_ticks(max(0, y - 2))
            ):
                return -1000
        return old


@lru_cache
def vehicle(cls, pace):
    return type("MonitorVehicle", (Monitor, revised.vehicle(cls, pace)), {})


def evaluate(c):
    fit = trial.fit
    p = fit.trial.MIXED if c.incoming else fit.trial.PICK
    d, _ = fit.warm.warm.source.rollout(
        c,
        fit.models(),
        reserve="local",
        guard=lambda cls: vehicle(cls, p.pace),
        dispatchers=trial.prices(p),
    )
    d["metrics"]["policy"] = LABEL
    return d


def run(seed):
    return trial.fit.trial.run(seed, evaluate)


def replay():
    validation.check()
    rows = []
    with ProcessPoolExecutor(8) as pool:
        for i, batch in enumerate(pool.map(run, RETEST), 1):
            rows.extend(batch)
            if i % 240 == 0:
                d = pd.DataFrame(rows)
                print(
                    i,
                    d.groupby(d.seed // 10000)[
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
                d.to_csv(path("safety"), index=False)


if __name__ == "__main__":
    replay()
