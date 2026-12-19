"""Check late loaded detours and reprioritize feasible fill jobs using the trained 5AC.24 heads."""

from functools import lru_cache
from concurrent.futures import ProcessPoolExecutor
import pandas as pd
from experiments import tour_value_p5ac as study
from src.planners.rl_dqn.rolling_return import straight, travel_ticks

fit = study.fit
base = study.base
LABEL = "5AC.24R Double-DQN"
path = study.path


def detour_allowed(origin, exit_col, gap, rack_gap, goods, face, remaining):
    """Can a loaded vehicle cross before the flame or a secondary shelf flash?"""
    y, x = origin
    if face[1] < x and gap <= 8 and remaining - travel_ticks(y) > 3.45 * gap:
        return False
    for row, col in goods:
        width = exit_col - col
        if width <= 8 and face[0] > row and rack_gap <= 8:
            arrival = remaining - travel_ticks(max(0, row - 2))
            deadline = 3.8 * (rack_gap - 1) + 3.25 * max(0, width - 3)
            if arrival + 3 > deadline:
                return False
    return True


class Loaded:
    def margin(self, face, lift):
        slack = super().margin(face, lift)
        if slack < 2 or self.goal and self.goal.slot and self.goal.face == face:
            return slack
        h = self.home[face]
        if (
            not self.value
            or self.tick < 12
            or face[0] <= self.origin[0]
            or h < max(24, self.home[self.position] - 2)
        ):
            return slack
        walk = len(straight(self.grid, self.position, face, self.heading)[2])
        remaining = travel_ticks(walk) + lift + travel_ticks(h)
        if detour_allowed(
            self.origin, self.exit[1], self.gap, self.rack_gap, self.case.goods, face, remaining
        ):
            return slack
        return -1000


class Quote:
    def adjust_bids(self, r, actions, est, x, bids, distance):
        scores = super().adjust_bids(r, actions, est, x, bids, distance)
        wait = next((scores[i] for i, a in enumerate(actions) if not a.slot), 0.0)
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            c = r.costs[a.slot][1] - r.costs[None][1]
            b = r.plans[a.slot]
            risk = x[i, 260]
            if r.mode == "queue":
                if a.slot in r.case.incoming:
                    if risk < 0.38 and c <= 48 and a.fire >= 4 and r.margins[a.slot] >= 4:
                        scores[i] = max(scores[i], wait + 2)
                elif (
                    not r.case.incoming
                    and not b.tail
                    and c >= 39
                    and a.value < 0.86 * c
                    and a.home >= 18
                ):
                    scores[i] = min(scores[i], wait - 1)
            elif a.slot in r.case.items:
                if c > 16 and a.value < 0.87 * c and not b.tail:
                    scores[i] = min(scores[i], wait - 2)
        return scores


@lru_cache
def vehicle(cls, pace):
    return type("Checked", (Loaded, fit.vehicle(cls, pace)), {})


@lru_cache
def prices(p):
    return tuple(type("Quoted", (Quote, cls), {}) for cls in fit.prices(p))


def evaluate(c):
    p = fit.trial.MIXED if c.incoming else fit.trial.PICK
    data, _ = fit.warm.warm.source.rollout(
        c,
        fit.models(),
        reserve="local",
        guard=lambda cls: vehicle(cls, p.pace),
        dispatchers=prices(p),
    )
    data["metrics"]["policy"] = LABEL
    return data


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
                print(i, flush=True)
                fit.warm.limited.expanded.report(d)
                d.to_csv(path("revised"), index=False)


if __name__ == "__main__":
    replay()
