"""Evaluate tighter deadlines at the two return crossings after the route expansion study."""

from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import pandas as pd
from experiments import passage_recovery_p5ac as expanded
from src.planners.rl_dqn.cadence import travel_ticks
from src.planners.rl_dqn.flow import straight
from src.planners.rl_dqn.passage_recovery import PassageRecovery
from src.core.heuristics import manhattan


base = expanded.base
LABEL = expanded.LABEL
path = expanded.path
KNOWN = expanded.KNOWN
DEV = expanded.DEV


def corner(c):
    (origin,) = c.frame(0)
    east = c.layout.floor.exit[1] - origin[1]
    near = min(manhattan(origin, s) for s in c.goods)
    return (origin[0] <= 7 and east <= 8) or (east <= 6 and near <= 7)


def allow_extra(origin, dock, face, home, done, now):
    y, x = origin
    east = dock[1] - x
    if face[1] < x:
        if home >= 24 and face[0] <= y:
            return False
        if done - travel_ticks(east) + 3 > 3.85 * y:
            return False
    if face[0] > y and (home >= 18 or now >= 10):
        if done - travel_ticks(y) + 2 > 4.25 * east:
            return False
    return True


@lru_cache
def guarded(cls):
    old = expanded.before.focused(cls)

    class Checked(PassageRecovery, old):
        def margin(self, face, lift):
            if not self.home[face]:
                return super().margin(face, lift)
            path = straight(self.grid, self.position, face, self.heading)[2]
            done = self.tick + travel_ticks(len(path)) + lift + travel_ticks(self.home[face])
            if not allow_extra(
                next(iter(self.case.frame(0))), self.exit, face, self.home[face], done, self.tick
            ):
                return old.margin(self, face, lift)
            return super().margin(face, lift)

    return Checked


def evaluate(c):
    if corner(c):
        d = expanded.before.evaluate(c)
        d["metrics"]["policy"] = LABEL
        return d
    return expanded.evaluate(c, guard=guarded)


def run(seed):
    c = base.training.make_case(seed)
    rows = []
    for mixed in (True, False):
        if not mixed:
            c.incoming = {}
        rows.append(base.audit(c, evaluate(c))[0])
    return rows


def check_cases():
    d = pd.read_csv(path("expanded"))
    return d[d.burned > 0].seed.unique().tolist()


def run_all():
    seeds = check_cases()
    first = len(seeds)
    seeds += [s for s in KNOWN if s not in seeds]
    with ProcessPoolExecutor(8) as pool:
        rows = []
        for i, batch in enumerate(pool.map(run, seeds), 1):
            rows.extend(batch)
            if i == first or i % 480 == 0 or i == len(seeds):
                print(i, flush=True)
                df = pd.DataFrame(rows)
                expanded.report(df)
                df.to_csv(path("limited"), index=False)


if __name__ == "__main__":
    run_all()
