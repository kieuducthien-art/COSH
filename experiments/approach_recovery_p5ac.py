"""Estimate a deadline for the final approach when a cascade can cut the eastern lane."""

from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import pandas as pd
from experiments import lock_recovery_p5ac as lock
from src.planners.rl_dqn.cadence import travel_ticks
from src.planners.rl_dqn.flow import straight
from src.simulation.cascade import initial_case

base = lock.base
path = lock.path
LABEL = lock.LABEL
baseline = lock.baseline
STRESS = range(1053000, 1053240)
KNOWN = (*lock.KNOWN, *STRESS)


def exposed(case):
    (origin,) = case.frame(0)
    east = case.layout.floor.exit[1]
    return east - origin[1] <= 6 or any(east - x <= 4 and y <= 6 for y, x in case.goods)


def miss(origin, dock, goods, gap, face, home, finish):
    y, x = origin
    if dock[1] - x <= 6 and face[1] < x and home >= 12 and finish + 3 > 3.6 * y:
        return True
    for row, col in goods:
        if dock[1] - col > 4 or row > 6:
            continue
        if face[0] >= row or face[1] < col:
            # A cascade spans the two outer cells of every connected rack.
            crossing = finish - travel_ticks(max(0, min(row, dock[1] - col) - 2))
            if crossing + 2 > 3.1 * (gap - 1):
                return True
    return False


@lru_cache
def screened(vehicle):
    class Reserve(vehicle):
        def margin(self, face, lift):
            slack = super().margin(face, lift)
            if slack < 2:
                return slack
            walk = len(straight(self.grid, self.position, face, self.heading)[2])
            h = self.home[face]
            finish = self.tick + travel_ticks(walk) + lift + travel_ticks(h)
            if miss(
                self.origin,
                self.exit,
                self.case.goods,
                self.plan_config["initial_gap"],
                face,
                h,
                finish,
            ):
                return -1000
            return slack

    return Reserve


def evaluate(c):
    if not exposed(c):
        return lock.evaluate(c)
    return lock.evaluate(c, screen=screened)


def one(seed):
    if not exposed(initial_case(seed)):
        return []
    c = base.training.make_case(seed)
    rows = []
    for mixed in (True, False):
        if not mixed:
            c.incoming = {}
        rows.append(base.audit(c, evaluate(c))[0])
    return rows


def select():
    previous = pd.read_csv(path("stress"))
    known = pd.concat(
        [pd.read_csv(path("closed")), previous[previous.policy == LABEL]], ignore_index=True
    )
    with ProcessPoolExecutor(8) as pool:
        rows = [r for batch in pool.map(one, KNOWN) for r in batch]
    changed = pd.DataFrame(rows)
    df = pd.concat([known[~known.seed.isin(changed.seed)], changed], ignore_index=True)
    if (
        len(df) != 2 * len(KNOWN)
        or df.duplicated(["seed", "mixed"]).any()
        or set(df.seed) != set(KNOWN)
    ):
        raise ValueError("Missing pairs")
    df["screened"] = df.seed.isin(changed.seed)
    df = df.drop(columns="tight")
    lock.earlier.first.limited.expanded.report(df)
    df.to_csv(path("approach"), index=False)
    lock.earlier.first.previous.prior.previous.validate(df)
    return df


if __name__ == "__main__":
    select()
