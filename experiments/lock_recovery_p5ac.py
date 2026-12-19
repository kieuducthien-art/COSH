"""Protect recalled orders in narrow corners, including within a single allocation tick."""

from functools import lru_cache
from concurrent.futures import ProcessPoolExecutor
import pandas as pd
from experiments import detour_recovery_p5ac as earlier
from src.planners.rl_dqn.cadence import travel_ticks
from src.planners.rl_dqn.flow import straight
from src.simulation.cascade import initial_case

base = earlier.base
path = earlier.path
LABEL = earlier.LABEL
REVIEW = range(1043000, 1043240)
KNOWN = (*earlier.KNOWN, *REVIEW)
baseline = earlier.baseline


def tight(c):
    (origin,) = c.frame(0)
    return origin[0] <= 7 and c.layout.floor.exit[1] - origin[1] <= 8


class Recalled:
    def step(self, case, t, fleet, live, entering):
        if t == 0:
            self.closed = set()
            for r in fleet:
                r.control_review = self
        self.in_progress = {r.number: r.goal.slot for r in live if r.goal and r.goal.slot}
        self.recall_start = len(self.fire_recalls)
        super().step(case, t, fleet, live, entering)
        self.close_now()

    def close_now(self):
        for _, number in self.fire_recalls[self.recall_start :]:
            if number in self.in_progress:
                self.closed.add(self.in_progress[number])
        return self.closed


@lru_cache
def guard(cls):
    class Review(baseline.focused(cls)):
        def actions(self, claimed=()):
            return super().actions(set(claimed) | self.control_review.close_now())

        def margin(self, face, lift):
            old = super().margin(face, lift)
            if old < 2 or self.tick < 6 or self.goal and self.goal.face == face:
                return old
            y, x = self.origin
            if face[1] >= x or face[0] > y or self.home[face] < 12:
                return old
            walk = len(straight(self.grid, self.position, face, self.heading)[2])
            finish = self.tick + travel_ticks(walk) + lift + travel_ticks(self.home[face])
            if finish - travel_ticks(self.exit[1] - x) + 3 > 3.85 * y:
                return -1000
            return old

    return Review


@lru_cache
def protected(cls):
    class ReviewDispatch(Recalled, cls):
        pass

    return ReviewDispatch


def evaluate(c, *, screen=None):
    if screen is not None and not tight(c):
        candidate = earlier.first
        if earlier.narrow_detour(c) or candidate.hold(c) or candidate.limited.corner(c):
            nets, types = baseline.options(c)
            d, _ = base.training.rollout(
                c,
                nets,
                reserve="local",
                dispatchers=types,
                guard=lambda cls: screen(baseline.focused(cls)),
            )
            d["metrics"]["policy"] = LABEL
            return d
        return candidate.limited.expanded.evaluate(
            c, guard=lambda cls: screen(candidate.limited.guarded(cls))
        )
    if not tight(c):
        return earlier.evaluate(c)
    nets, types = baseline.options(c)
    data, _ = base.training.rollout(
        c,
        nets,
        reserve="local",
        dispatchers=tuple(protected(t) for t in types),
        guard=guard if screen is None else lambda cls: screen(guard(cls)),
    )
    data["metrics"]["policy"] = LABEL
    return data


def one(seed):
    if not tight(initial_case(seed)):
        return []
    c = base.training.make_case(seed)
    rows = []
    for m in [True, False]:
        if not m:
            c.incoming = {}
        rows.append(base.audit(c, evaluate(c))[0])
    return rows


def select():
    raw = pd.read_csv(path("review"))
    known = pd.concat([pd.read_csv(path("guarded")), raw[raw.policy == LABEL]], ignore_index=True)
    with ProcessPoolExecutor(7) as pool:
        rows = [r for batch in pool.map(one, KNOWN) for r in batch]
    changed = pd.DataFrame(rows)
    df = pd.concat([known[~known.seed.isin(changed.seed)], changed], ignore_index=True)
    if (
        len(df) != len(KNOWN) * 2
        or df.duplicated(["seed", "mixed"]).any()
        or set(df.seed) != set(KNOWN)
    ):
        raise ValueError("Missing shifts")
    df["tight"] = df.seed.isin(changed.seed)
    df = df.drop(columns="narrow_detour")
    earlier.first.limited.expanded.report(df)
    df.to_csv(path("closed"), index=False)
    earlier.first.previous.prior.previous.validate(df)
    return df


if __name__ == "__main__":
    select()
