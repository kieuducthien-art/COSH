"""Bound time through crossings and preserve a clear home lane on the rolling planner."""

from functools import lru_cache

from experiments import rolling_p5ac as trial
from src.planners.rl_dqn.rolling_return import travel_ticks, straight
from src.simulation.pedestrians import nearby

base = trial.base
path = trial.path
LABEL = trial.LABEL
baseline = trial.baseline
KNOWN = trial.KNOWN
DEV = (*trial.DEVELOPMENT, *trial.REVIEW)


def exposed_crossing(origin, dock, goods, gap, face, home, finish, tick):
    y, x = origin
    east = dock[1] - x
    if face[1] < x and home >= 16:
        clear = finish - travel_ticks(max(0, east - 2))
        if (tick >= 5 or y <= 6) and clear + 4 > 4.05 * y:
            return True
    if face[0] > y and home >= 18:
        clear = finish - travel_ticks(max(0, y - 2))
        if tick >= 8 and clear + 2 > 4.45 * east:
            return True
    for row, col in goods:
        width = dock[1] - col
        if row <= 6 and width <= 4 and home >= 15 and face[0] >= row:
            if finish - travel_ticks(max(0, row - 2)) + 2 > 4 * (gap - 1) + 3.5 * (width - 3):
                return True
    return False


class Crossings:
    def margin(self, face, lift):
        slack = super().margin(face, lift)
        if (
            slack < 2
            or self.home[face] < 15
            or self.goal
            and self.goal.slot
            and self.goal.face == face
        ):
            return slack
        walk = len(straight(self.grid, self.position, face, self.heading)[2])
        h = self.home[face]
        finish = self.tick + travel_ticks(walk) + lift + travel_ticks(h)
        if exposed_crossing(
            self.origin,
            self.exit,
            self.case.goods,
            self.plan_config["initial_gap"],
            face,
            h,
            finish,
            self.tick,
        ):
            return -1000
        return slack


class Direct:
    def propose(self, policy, forbidden):
        q, mode = super().propose(policy, forbidden)
        if (
            mode not in ("go", "home")
            or self.position == q
            or not self.goal
            or self.detouring
            or self.cut
        ):
            return q, mode
        goal = self.goal.face
        if goal == self.position:
            return q, mode
        path = straight(self.grid, self.position, goal, self.heading)[2]
        p = path[0]
        if p == q or p in self.neighbors or p in forbidden or p in self.danger:
            return q, mode
        if self.front.field[p] < 5 or any(
            u in self.danger or self.front.field[u] < 4 for u in path[:6]
        ):
            return q, mode
        if nearby(self.position, self.case.people[self.tick]):
            return q, mode
        self.path = None
        return p, mode


@lru_cache
def vehicle(cls, pace):
    class Checked(Direct, Crossings, trial.vehicle(cls, pace)):
        pass

    return Checked


def evaluate(c):
    return trial.simulate(c, vehicle)


def run(seed):
    return trial.run(seed, evaluate)


if __name__ == "__main__":
    trial.study(DEV, "guard", run)
