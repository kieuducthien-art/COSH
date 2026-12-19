"""5AC.13: price routes with explicit aisle deadlines and minimum slack on approach.

Experimental branches retain 5AC.12 network inputs, action masks and the net
handoff filter. The paired forecast in experiments/horizon_p5ac.py chooses once,
at the initial alarm, before any vehicle is dispatched.
"""

from src.planners.rl_dqn.flow import graph, straight
from src.planners.rl_dqn.delivery import steps
from src.core.heuristics import manhattan
from src.planners.rl_dqn.cadence import travel_ticks
from src.planners.rl_dqn.balance import BundlePick, BalanceDispatch


class Horizon(BundlePick):
    def deadline(self, q):
        if q == self.exit:
            return 999
        if q in self.values:
            return self.values[q]
        d = int(self.front.field[q])
        if d < 3 or q in self.danger:
            return -999
        rate = self.plan_config["pace13"]
        danger = rate * d
        if self.rack_gap <= 12:
            gap = min(manhattan(s, q) for s in self.case.goods)
            danger = min(
                danger,
                self.plan_config["blast13"] * (self.rack_gap - 1)
                + max(0, gap - 2 - int(self.plan_config["extend13"])) * rate,
            )
        self.values[q] = danger
        return danger

    def margin(self, face, lift):
        """Check both legs against observed hazards, including shortest detours."""
        self.refresh()
        active = self.goal and self.goal.slot and self.goal.face == face
        extend = self.plan_config["extend13"]
        old = super().margin(face, lift) if extend else -1000
        if old >= 2:
            return old
        if self.door <= 5 or face in self.danger or self.distance_to_fire(face) < 3:
            return -1000
        pos = self.position
        d = self.home[pos]
        h = self.home[face]
        if not active and (
            self.tick >= 31
            or h > 35
            or self.tick > 10
            and h > d + 8
            and h >= 19
            or self.tick > 16
            and h > d + 4
        ):
            return -1000
        if (
            extend
            and any(
                (y <= 4 and face[1] < x) or (x >= 115 and face[0] > y) for y, x in self.case.goods
            )
            and self.rack_gap <= 8
        ):
            return old
        if (
            extend
            and h > 16
            and (
                (self.top <= 5 and face[1] < self.origin[1])
                or (self.gap <= 5 and face[0] > self.origin[0])
            )
        ):
            return old
        path = straight(self.grid, pos, face, self.heading)[2]
        work = travel_ticks(len(path)) + lift
        if not active and self.tick + work + travel_ticks(h) > 54:
            return -1000
        margin = self.depart(face) - work
        if margin < (0 if active else 2):
            return -1000
        if not all(self.deadline(q) > travel_ticks(i) for i, q in enumerate(path, 1)):
            # Search every shortest approach, pruning cells missed before their deadline.
            dist = steps(self.grid, face)
            front = {pos}
            for i in range(1, len(path) + 1):
                front = {
                    q
                    for p in front
                    for q in graph(self.grid)[p]
                    if dist[q[0] * self.grid.cols + q[1]] == len(path) - i
                    and self.deadline(q) > travel_ticks(i)
                }
                if not front:
                    return -1000
        return max(2, margin)


class HorizonDispatch(BalanceDispatch):
    def adjust_bids(self, r, actions, est, x, bids, distance):
        result = self.model.scores(x) * self.cfg["q_v2"]
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            score = r.utilities[a.slot]
            if r.mode == "queue":
                if self.cfg["extend13"] and not r.case.incoming:
                    if r.plans[a.slot].tail:
                        score += 6
                    elif a.home > 20:
                        score -= 5
                elif self.cfg["extend13"] and a.slot in r.case.incoming and a.fire <= 4:
                    score -= 5
                if a.slot in r.case.incoming:
                    if r.plans[a.slot].tail:
                        score += 1
                if self.peers:
                    score -= max(0, 5 - min(manhattan(a.face, p) for p in self.peers))
                if r.tick > 8 and not r.case.incoming and not r.plans[a.slot].tail and a.home <= 14:
                    score += 2
            else:
                score += 5 if not r.value and not r.productive else 0
                if a.slot in r.intended:
                    score += 3
            # Features 168 and 178 are the relay indicator and normalized net quote.
            result[i] += score + 0.16 * x[i, 168] * x[i, 178] * 100
        return result


class CrossingGuard(Horizon):
    """Recheck extensions against absolute time since the initial alarm.

    A new stop on the other side of the fire needs enough time to reach
    the boundary crossing, even if the observed front has been slow.
    """

    def congestion(self, axis, edge):
        return 0

    def margin(self, face, lift):
        self.refresh()
        active = self.goal and self.goal.slot and self.goal.face == face
        if not active and self.mode != "queue" and self.tick >= 10:
            y, x = self.origin
            east = self.exit[1] - x
            home = self.home[face]
            path = straight(self.grid, self.position, face, self.heading)[2]
            finish = self.tick + travel_ticks(len(path)) + lift + travel_ticks(home)
            if home >= 22 and (
                (face[1] < x and finish + self.congestion(1, x) - travel_ticks(east) > 5.0 * y)
                or (face[0] > y and finish + self.congestion(0, y) - travel_ticks(y) > 5.0 * east)
            ):
                return -1000
        return super().margin(face, lift)


class ConvoyGuard(CrossingGuard):
    """Reserve two ticks per peer approaching the same crossing."""

    def congestion(self, axis, edge):
        return 2 * sum(
            1
            for p in self.neighbors
            if p != self.position and (p[0] > edge if axis == 0 else p[1] < edge)
        )


class CompactGuard(ConvoyGuard):
    """Keep short runs in a corner exposed on both sides of the exit."""

    def margin(self, face, lift):
        self.refresh()
        active = self.goal and self.goal.slot and self.goal.face == face
        if not active:
            far = self.home[face]
            path = straight(self.grid, self.position, face, self.heading)[2]
            finish = self.tick + travel_ticks(len(path)) + lift + travel_ticks(far)
            # If a blast can cover the top aisle at the dock, reserve a
            # full crossing for the first vehicle before launching another.
            if any(y <= 2 and self.exit[1] - x <= 4 for y, x in self.case.goods):
                if self.mode == "queue" and self.neighbors and far >= 10:
                    return -1000
                if finish > 3 * (self.rack_gap - 1) + 3:
                    return -1000
            for y, x in self.case.goods:
                if (
                    y <= 4
                    and face[1] < x
                    and finish - travel_ticks(self.exit[1] - x) > 3.2 * (self.rack_gap - 1)
                ):
                    return -1000
            if face[0] >= self.origin[0] and finish - travel_ticks(self.origin[0]) > 3 * self.gap:
                return -1000
        return super().margin(face, lift)


def first_corner(scene):
    (point,) = scene.frame(0)
    east = scene.layout.floor.exit[1] - point[1]
    return (
        east <= 5
        and min(y for y, x in scene.goods) <= 4
        and min(manhattan(point, s) for s in scene.goods) <= 7
    )


def corner(scene):
    return first_corner(scene) or any(
        y <= 2 and scene.layout.floor.exit[1] - x <= 4 for y, x in scene.goods
    )
