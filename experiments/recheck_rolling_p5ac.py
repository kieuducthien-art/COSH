"""Recheck the remaining north and east passage time before and during each order."""

from functools import lru_cache
from experiments import rolling_p5ac as trial
from src.planners.rl_dqn.rolling_return import dispatchers, travel_ticks as T, straight

DEV = (*trial.DEVELOPMENT, *trial.REVIEW)
base = trial.base
LABEL = trial.LABEL
path = trial.path


def crossing(origin, dock, face, remaining, top, gap, tick, active):
    y, x = origin
    east = dock[1] - x
    lead = 2 if active else 4
    if face[1] < x and face[0] <= y:
        north = remaining - T(max(0, east - 2))
        if top <= 6 and (tick >= 4 or y <= 5) and north + lead > top * 4.25:
            return False
    if face[0] > y and face[1] >= x:
        south = remaining - T(max(0, y - 2))
        if gap <= 6 and tick >= 8 and south + lead > gap * 4.4:
            return False
    return True


class Recheck:
    def margin(self, face, lift):
        slack = super().margin(face, lift)
        h = self.home[face]
        if slack < 2 or h < 15:
            return slack
        active = self.goal and self.goal.slot and self.goal.face == face
        walk = len(straight(self.grid, self.position, face, self.heading)[2])
        remaining = T(walk) + lift + T(h)
        if not crossing(
            self.origin, self.exit, face, remaining, self.top, self.gap, self.tick, active
        ):
            return -1000
        if h >= 20 and self.plan_config["initial_gap"] <= 8:
            for row, col in self.case.goods:
                w = self.exit[1] - col
                if (
                    row <= 6
                    and w <= 4
                    and face[0] >= row
                    and remaining - T(max(0, row - 2)) + 2 > 4 * (self.rack_gap - 1) + 3.5 * (w - 3)
                ):
                    return -1000
        return slack


class Cost:
    def adjust_bids(self, r, actions, est, x, bids, distance):
        z = super().adjust_bids(r, actions, est, x, bids, distance)
        wait = next((z[i] for i, a in enumerate(actions) if not a.slot), 0.0)
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            c = r.costs[a.slot][1] - r.costs[None][1]
            b = r.plans[a.slot]
            tail = sum(r.case.items[s][1] for s in b.tail)
            risk = x[i, 260]
            if r.mode == "queue":
                if a.slot in r.case.incoming:
                    if risk < self.tariff.risk:
                        z[i] += 1.55 * (16 - a.home) + 0.22 * (tail - b.detour - 8)
                elif not r.case.incoming:
                    z[i] += (0.44 if r.door >= 16 else 0.18) * (
                        a.value + 0.5 * tail - 0.4 * c - 10 * risk
                    )
            else:
                z[i] += 0.54 * (a.value - 0.79 * c - 0.21 * max(0, c - 6))
                if c > 15 and c > 1.12 * a.value and not b.tail:
                    z[i] = min(z[i], wait - 1)
        return z


@lru_cache
def prices(p):
    return tuple(type("Style", (Cost, cl), {}) for cl in dispatchers(p))


@lru_cache
def vehicle(cls, pace):
    return type("Active", (Recheck, trial.vehicle(cls, pace)), {})


def evaluate(c):
    return trial.simulate(c, vehicle, prices)


def run(seed):
    return trial.run(seed, evaluate)


if __name__ == "__main__":
    trial.study(DEV, "recheck", run)
