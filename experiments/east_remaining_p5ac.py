"""Regression run for a narrowing east aisle after the independent C test."""

from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import pandas as pd
from experiments import final_remaining_p5ac as final
from src.planners.rl_dqn.rolling_return import straight, travel_ticks

monitor = final.monitor
trial = monitor.trial
path = final.path
LABEL = "5AC.25T Double-DQN"
SEEDS = (*final.FINAL, *monitor.RETEST)


def enough_time(origin, face, edge, initial, home, tick, remaining):
    if tick < 7 or home < 22 or edge > 7 or initial - edge < 2 or face[0] <= origin[0]:
        return True
    return remaining + 4 - travel_ticks(max(0, origin[0] - 2)) <= 3.2 * edge


class EastMargin:
    def margin(self, face, lift):
        old = super().margin(face, lift)
        if old < 2 or self.top > 3:
            return old
        h = self.home[face]
        walk = len(straight(self.grid, self.position, face, self.heading)[2])
        remaining = travel_ticks(walk) + lift + travel_ticks(h)
        if not enough_time(
            self.origin, face, self.gap, self.exit[1] - self.origin[1], h, self.tick, remaining
        ):
            return -1000
        return old


@lru_cache
def vehicle(cls, pace):
    return type("EastVehicle", (EastMargin, monitor.vehicle(cls, pace)), {})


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
    final.check()
    rows = []
    with ProcessPoolExecutor(8) as pool:
        for i, batch in enumerate(pool.map(run, SEEDS), 1):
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
                d.to_csv(path("east"), index=False)


def data():
    groups = final.data()
    rows = pd.read_csv(path("east"))
    if not rows.policy.eq(LABEL).all() or set(rows.seed) != set(SEEDS):
        raise ValueError("Incomplete east aisle retest")
    for key, group in groups.items():
        subset = rows[rows.seed.isin(group.seed)]
        data = pd.concat([group, subset.assign(name="5AC.25T")], ignore_index=True)
        final.validation.shared.compare(
            data, group.seed.unique(), order=data.name.unique(), label=LABEL
        )
        groups[key] = data
    return groups


def incidents():
    runs = {}
    import sys

    for seed in (1133064, 1133166):
        _, scene, _, _ = final.validation.shared.replay(seed, sys.modules[__name__], monitor)
        runs[seed] = scene
    final.validation.export(runs, "remaining-east.js")


def publish():
    final.validation.dashboard(data())
    incidents()


if __name__ == "__main__":
    replay()
    publish()
