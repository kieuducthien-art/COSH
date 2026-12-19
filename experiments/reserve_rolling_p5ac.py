"""Late outbound extensions must leave a lane open after the last lift."""

from functools import lru_cache
from experiments import recheck_rolling_p5ac as previous

trial = previous.trial
base = trial.base
LABEL = trial.LABEL


def late_detour(tick, gap, here, home, south):
    return tick >= 16 and gap <= 6 and south and home >= max(18, here + 3)


class Reserve:
    def margin(self, face, lift):
        slack = super().margin(face, lift)
        if slack < 2 or self.goal and self.goal.slot and self.goal.face == face:
            return slack
        if late_detour(
            self.tick, self.gap, self.home[self.position], self.home[face], face[0] > self.origin[0]
        ):
            return -1000
        return slack


class Savings:
    def adjust_bids(self, r, actions, est, x, bids, distance):
        z = super().adjust_bids(r, actions, est, x, bids, distance)
        if r.mode != "queue":
            return z
        wait = next((z[i] for i, a in enumerate(actions) if not a.slot), 0.0)
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            cost = r.costs[a.slot][1] - r.costs[None][1]
            b = r.plans[a.slot]
            if a.slot in r.case.incoming:
                if a.home <= 13 and x[i, 260] < self.tariff.risk:
                    z[i] += 2 * (14 - a.home)
            elif not r.case.incoming:
                if b.tail:
                    if r.door >= 16 and x[i, 260] < 0.24:
                        z[i] += 8
                elif cost > 34 and cost > a.value and x[i, 260] > 0.16:
                    z[i] = min(z[i], wait - 1)
        return z


@lru_cache
def prices(p):
    return tuple(type("Style", (Savings, cl), {}) for cl in previous.prices(p))


@lru_cache
def vehicle(cls, pace):
    return type("Active", (Reserve, previous.vehicle(cls, pace)), {})


def evaluate(c):
    return trial.simulate(c, vehicle, prices)


def run(seed):
    return trial.run(seed, evaluate)


if __name__ == "__main__":
    trial.study(previous.DEV, "reserve", run)
