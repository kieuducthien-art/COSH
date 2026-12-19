"""Route-aware 5AC.22 deployment, including the older narrow-corner controllers."""

from functools import lru_cache
from concurrent.futures import ProcessPoolExecutor
import pandas as pd
from experiments import train_clearance_p5ac as fit, publish_recovery_p5ac as prior
from src.planners.rl_dqn.flow import straight, graph
from src.planners.rl_dqn.cadence import travel_ticks as T
from src.simulation.pedestrians import nearby

baseline = prior.trial
base = fit.base
path = fit.path
LABEL = fit.LABEL
KNOWN = (*baseline.KNOWN, *prior.FRESH)
VALID = range(1072000, 1072064)
first = baseline.lock.earlier.first


@lru_cache
def screen(cls, router):
    class Safety(router, cls):
        def margin(self, face, lift):
            old = super().margin(face, lift)
            if old < 2:
                return old
            y, x = self.origin
            h = self.home[face]
            east = self.exit[1] - x
            gap = self.plan_config["initial_gap"]
            work = T(len(straight(self.grid, self.position, face, self.heading)[2])) + lift
            end = self.tick + work + T(h)
            active = self.goal and self.goal.slot and self.goal.face == face
            if east <= 6 and face[1] < x and h >= 12:
                crossing = end - T(max(0, east - 2))
                if crossing + 3 > 3.6 * y and (
                    h >= 24 or self.tick >= 9 and not active or crossing + 1 > 4.5 * y
                ):
                    return -1000
            for row, col in self.case.goods:
                d = self.exit[1] - col
                if row > 6 or d > 4:
                    continue
                if face[0] < row and face[1] >= col:
                    continue
                last = end - T(max(0, min(row, d) - 2))
                if last + 2 <= 3.1 * (gap - 1):
                    continue
                west = face[1] < col
                cross = end - T(max(0, (d if west else row) - 2))
                lane = row if west else d
                # Require extra reserve if a secondary fire can span the whole aisle.
                if lane <= 3 and cross + 2 > 3.1 * (gap - 1):
                    return -1000
                if lane == 4 and h >= 13 and cross + 2 > 3.25 * (gap - 1):
                    return -1000
                if cross + 1 > min(4.8 * (gap - 1), self.tick + 4 * (self.rack_gap - 1)) + 3.5 * (
                    lane - 3
                ):
                    return -1000
            return old

    return Safety


class OuterLane:
    """Cross a shelf partition on the outer side before approaching the flame."""

    single_retreat = True

    def propose(self, policy, forbidden):
        q, mode = super().propose(policy, forbidden)
        self.detouring = False
        if mode == "go":
            self.retreated = False
        if mode != "home" or q == self.position or not self.goal or self.goal.slot:
            return q, mode
        y, x = self.position
        east = self.exit[1] - 3
        if y <= self.origin[0] or not self.origin[1] < x < east:
            return q, mode
        if self.mana < self.home[self.position] + self.plan_config["buffer_ticks"] + 6:
            return q, mode
        if nearby(self.position, self.case.people[self.tick]):
            return q, mode
        direct = (q, *straight(self.grid, q, self.exit, None)[2][:7])
        if min(self.front.field[u] for u in direct) > 2:
            return q, mode
        # Reach the far side of the partition by a horizontal aisle.
        # The earlier trial also searched two rows south. Repeated retreats
        # could oscillate if a pedestrian interrupted the crossing.
        rows = [y, y + 1] if self.single_retreat else [y, y + 1, y - 1, y + 2]
        for row in rows:
            if self.single_retreat and row > y and getattr(self, "retreated", False):
                continue
            if row < 0 or row >= self.grid.rows:
                continue
            across = tuple((row, j) for j in range(x + 1, east + 1))
            reach = tuple((k, x) for k in range(y + 1, row + 1)) if row >= y else ((row, x),)
            leg = reach + across
            if not all(
                self.grid.is_walkable(u) and u not in self.danger and self.front.field[u] >= 4
                for u in leg
            ):
                continue
            v = leg[0]
            if v == q or v in forbidden or v in self.neighbors:
                break
            if row > y:
                self.retreated = True
            self.path = None
            self.detouring = True
            return next(u for u in self.grid.adjacent(self.position) if u == v), mode
        return q, mode

    def extra_step(self, mid, mode, blocked):
        if getattr(self, "detouring", False):
            self.armed = False
            return None
        return super().extra_step(mid, mode, blocked)


class RepeatedRetreat(OuterLane):
    single_retreat = False


class Detour:
    def propose(self, policy, forbidden):
        q, mode = super().propose(policy, forbidden)
        self.detouring = False
        if (
            mode != "home"
            or q == self.position
            or not self.goal
            or self.goal.slot
            or self.position[0] <= self.origin[0]
            or self.position[1] <= self.origin[1]
        ):
            return q, mode
        if nearby(self.position, self.case.people[self.tick]) or self.front.field[q] > 4:
            return q, mode

        # A partition may funnel the shortest route directly towards the front.
        # Accept a one-cell retreat only if it leads to a wider escape path.
        def width(v):
            return min(
                self.front.field[u] for u in (v, *straight(self.grid, v, self.exit, None)[2][:7])
            )

        if width(q) > 2:
            return q, mode
        for v in graph(self.grid)[self.position]:
            if v in forbidden or v in self.neighbors or v in self.danger or v[1] < self.position[1]:
                continue
            if width(v) >= 4:
                self.path = None
                self.detouring = True
                return v, mode
        return q, mode

    def extra_step(self, mid, mode, blocked):
        if getattr(self, "detouring", False):
            self.armed = False
            return None
        return super().extra_step(mid, mode, blocked)


def evaluate(c, router=OuterLane):
    def protect(cls):
        return screen(cls, router)

    if (
        baseline.lock.tight(c)
        or baseline.lock.earlier.narrow_detour(c)
        or first.hold(c)
        or first.limited.corner(c)
    ):
        d = baseline.lock.evaluate(c, screen=protect)
    else:
        d = fit.rollout(c, fit.models(), guard=lambda cls: protect(fit.limited.guarded(cls)))[0]
    d["metrics"]["policy"] = LABEL
    return d


def run(seed, router=OuterLane):
    c = base.training.make_case(seed)
    rows = []
    for mixed in [True, False]:
        if not mixed:
            c.incoming = {}
        rows.append(base.audit(c, evaluate(c, router))[0])
    return rows


def audit(tag="safe"):
    from functools import partial

    router = {"safe": OuterLane, "outer": RepeatedRetreat, "audit": Detour}[tag]

    rows = []
    with ProcessPoolExecutor(8) as pool:
        for i, batch in enumerate(pool.map(partial(run, router=router), (*VALID, *KNOWN)), 1):
            rows.extend(batch)
            if i % 480 == 0 or i == len(VALID) or i == len(KNOWN) + len(VALID):
                print(i, flush=True)
                table = pd.DataFrame(rows)
                fit.limited.expanded.report(table)
                table.to_csv(path(tag), index=False)


if __name__ == "__main__":
    audit()
