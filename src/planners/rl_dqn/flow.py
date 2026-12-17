"""5P. Detect only within three cells. Search short sequences of steps, turns and waits."""

from heapq import heappop, heappush
from itertools import count
from functools import lru_cache
import numpy as np
from src.core.heuristics import manhattan
from src.planners.rl_dqn.gate import GateVehicle, GateDispatch
from src.planners.rl_dqn.delivery import graph, steps
from src.simulation.steering import direction, change
from src.simulation.pedestrians import nearby

POLICY = "5P Double-DQN"
HORIZON = 5


@lru_cache(maxsize=90000)
def straight(grid, start, end, heading):
    """Minimum steering among shortest paths, by dynamic programming on BFS levels."""
    if start == end:
        return 0, heading, ()
    depth = steps(grid, end)
    cols = grid.cols
    d = depth[start[0] * cols + start[1]]
    best = None
    for q in graph(grid)[start]:
        if depth[q[0] * cols + q[1]] != d - 1:
            continue
        h = direction(start, q)
        cost, last, tail = straight(grid, q, end, h)
        candidate = (cost + change(heading, h) * 0.5, last, (q,) + tail)
        if best is None or candidate[0] < best[0]:
            best = candidate
    return best


def forecast(case, t, seen):
    """Use one-step intent and past velocity, not the future patrol or fire timeline."""
    paths = []
    for i in seen:
        p = case.people[t][i]
        q = case.people[t + 1][i]
        old = p if p != q or t == 0 else case.people[t - 1][i]
        dy, dx = q[0] - old[0], q[1] - old[1]
        path = [p, q]
        for k in range(2, HORIZON + 1):
            y, x = path[-1]
            dest = (y + dy, x + dx)
            path.append(
                dest
                if (k % 2 == 1) == (p != q) and case.layout.floor.grid.is_walkable(dest)
                else path[-1]
            )
        paths.append(path)
    return list(zip(*paths))


def local_path(grid, start, end, heading, people, blocked, occupied, penalty, deploy=True):
    """Time-expanded A*. Terminal cost is remaining static distance. Minimise
    ticks + turns + proximity, with a hard constraint for predicted occupancy.
    """
    D = steps(grid, end)
    edges = graph(grid)

    def h(p):
        return D[p[0] * grid.cols + p[1]]

    order = count()
    queue = [(h(start), 0, next(order), start, heading, ())]
    best = {(start, heading, 0): 0}
    expanded = 0
    while queue:
        cost, _, _, p, facing, path = heappop(queue)
        k = len(path)
        g = best[p, facing, k]
        if cost > g + h(p) + 1e-9:
            continue
        expanded += 1
        if p == end or k == len(people) - 1:
            return path, expanded
        for q in (*edges[p], p):
            if q in blocked or q in people[k] or q in people[k + 1] or (k == 0 and q in occupied):
                continue
            face = direction(p, q) if p != q else facing
            near = min((manhattan(q, b) for b in people[k + 1]), default=4)
            debit = 1 + 0.5 * change(facing, face) if face is not None else 1
            value = (
                g
                + debit
                + penalty * (1 if near == 1 else (0.08 if deploy else 0.12) if near == 2 else 0)
                + (0.65 if deploy and p == q else 0)
            )
            key = q, face, k + 1
            if value >= best.get(key, float("inf")):
                continue
            best[key] = value
            heappush(queue, (value + h(q), h(q), next(order), q, face, path + (q,)))
    return (), expanded


class FlowVehicle(GateVehicle):
    def __init__(self, *args):
        super().__init__(*args)
        self.avoidance = []

    def estimate(self, face, lift):
        first, h, out = straight(self.grid, self.position, face, self.heading)
        back, _, home = straight(self.grid, face, self.exit, h)
        return first + back, len(out) + len(home) + lift + first + back

    def margin(self, face, lift):
        cfg = self.plan_config
        if (
            cfg.get("deploy")
            and self.tick >= 8
            and self.distance_to_fire(self.exit) >= 8
            and not getattr(self, "fast_front", False)
        ):
            east = max(p[1] for p in self.burned)
            # An approach on the dock side doesn't cross the ignition corridor.
            if (
                face[1] > east + 1
                and self.distance_to_fire(face) >= 5
                and len(self.burned) < self.tick
            ):
                self.plan_config = {**cfg, "near_pace": cfg["east_pace"], "east": False}
        try:
            base = super().margin(face, lift)
        finally:
            self.plan_config = cfg
        if self.plan_config.get("deploy") and base >= self.plan_config["fire_buffer"]:
            y, x = next(iter(self.case.frame(0)))
            top = min(p[0] for p in self.burned)
            east = max(p[1] for p in self.burned)
            d = steps(self.grid, face)
            service = d[self.position[0] * self.grid.cols + self.position[1]] + lift
            # Avoid long, low-value extensions across a short dock approach
            # even before the initial ignition starts spreading.
            if (
                y <= 5
                and self.exit[1] - x <= 8
                and self.tick >= 8
                and face[0] >= 20
                and self.home[face] > self.home[self.position]
                and service + self.home[face] > 4 * (self.exit[1] - x)
            ):
                return -1000
            # A fire rising towards the top return lane can strand a car on
            # either side of a rack, even when its own cell is still clear.
            if (
                face[1] < x
                and face[0] <= 3
                and top <= 4
                and y - top >= 2
                and self.tick >= 10
                and east - face[1] + face[0] + service >= 3 * top
                and east >= self.position[1]
                and len(self.burned) >= 7
            ):
                return -1000
            # When the fire has already reached the last aisle, check loaded
            # extensions west of the front even if the destination is far from it.
            if self.tick >= 16 and self.value and face[1] < x and self.position[1] < x:
                if (
                    east >= self.exit[1] - 5
                    and self.home[face] > self.home[self.position]
                    and service + self.home[face] > 3.5 * top
                ):
                    return -1000
                if (
                    face[0] > y
                    and self.position[0] < y
                    and self.home[face] >= 30
                    and x - face[1] <= 6
                ):
                    return -1000
            # A long trip down the eastern edge can still be trapped when the
            # fire reaches the final column below the dock. Budget the trip
            # to the crossing row, not just the distance to the exit.
            if face[0] > y and self.tick >= 6:
                growth = len(self.burned) - len(self.case.frame(max(0, self.tick - 8)))
                east_gap = self.exit[1] - east
                duration = service + self.home[face]
                # A shallow ignition leaves little room between the easternmost
                # flames and the single approach to the dock. Include short
                # putaways and the remaining lift time in this check.
                if y <= 5 and top <= 2 and east_gap <= 5 and east > x:
                    if duration > 2 * self.distance_to_fire((1, self.exit[1] - 1)):
                        return -1000
                # Do not extend a trip beyond the last cross aisle if the
                # eastern fire front is advancing and the trip back is long.
                if (
                    y >= 6
                    and top <= 5
                    and east - x >= 2
                    and east_gap <= 8
                    and face[0] >= y + 12
                    and self.tick >= 16
                ):
                    if (
                        duration - y > 3 * east_gap
                        and self.home[face] >= 26
                        and face[1] <= east + 2
                    ):
                        return -1000
                if (
                    y <= 5
                    and (face[1] >= x or (self.value and top <= 1 and east > x))
                    and face[0] >= 10
                    and len(self.burned) * 2 >= self.tick
                    and (east > x or top < y or self.mode == "queue")
                ):
                    # The dock has only one access cell. Protect the southern
                    # approach when a shallow ignition starts spreading.
                    neck = (1, self.exit[1] - 1)
                    if (
                        (
                            east_gap <= 7
                            or (
                                top <= 1
                                and self.tick >= 12
                                and len(self.burned) * 3 >= self.tick * 2
                            )
                        )
                        and duration > 3.5 * self.distance_to_fire(neck)
                        and (self.home[face] > self.home[self.position] or growth >= 7)
                        and (east_gap <= 7 or face[0] >= 24 or self.value and growth >= 9)
                    ):
                        return -1000
                # An accelerating front can split the eastern corridor. Avoid
                # starting a crossing to the far side or extending beyond it.
                if (
                    self.mode == "queue"
                    and self.tick >= 25
                    and east_gap <= 6
                    and top <= 4
                    and growth >= 10
                    and duration > 3 * east_gap
                ):
                    return -1000
                if (
                    y >= 6
                    and east - x >= 3
                    and self.position[1] >= x
                    and face[1] < x
                    and self.position[0] >= y
                    and duration > 4 * east_gap
                ):
                    return -1000
                # A car leaving the dock side for the far side of a
                # growing fire must still have time to recross the top aisle.
                if (
                    (self.value or x - face[1] >= 5)
                    and self.position[1] >= x
                    and face[1] < x
                    and self.position[0] >= y
                    and self.tick >= 12
                    and growth >= 4
                    and top < y
                    and service + face[0] + east - face[1] > 4 * top
                ):
                    return -1000
                if y >= 6 and east_gap <= 8 and self.position[0] >= y - 2:
                    if (
                        face[1] < x
                        and self.position[1] >= x
                        and self.tick >= 16
                        and duration - y > 4 * east_gap
                        and east_gap <= 7
                    ):
                        return -1000
                    if (
                        growth >= 6
                        and east - x >= 2
                        and duration - y > 2.5 * east_gap
                        and self.tick >= 14
                        and (
                            east_gap <= 5
                            or (growth >= 10 and east - x >= 5 and face[1] - east <= 4)
                        )
                        and face[0] >= y + 6
                    ):
                        return -1000
                    if (
                        growth >= 5
                        and east - x >= 3
                        and self.distance_to_fire(face) <= 4
                        and face[1] <= east
                    ):
                        return -1000
            # When the top row has been reached, avoid a lift underneath
            # the moving front if only a few cells of clearance remain.
            if (
                top == 0
                and face[0] > y
                and face[1] <= east
                and self.position[1] >= east
                and self.distance_to_fire(face) <= 4
                and self.tick >= 10
            ):
                return -1000
            if (
                face[1] < east
                and 3 <= y
                and top <= 6
                and x >= self.exit[1] - 7
                and (top < y or len(self.burned) >= 3)
            ):
                # Require time to cross back east before the top lane closes.
                cross = service + face[0] + east - face[1] + 2
                if cross > max(1, top) * (4 if self.tick < 10 else 3.5):
                    return -1000
            if (
                self.tick >= 6
                and face[0] > y
                and x - 2 <= face[1] <= east + 1
                and self.position[0] < y
            ):
                if len(self.burned) >= self.tick * 0.7 and service + self.home[
                    face
                ] > 4 * self.distance_to_fire(face):
                    return -1000
        if self.plan_config.get("deploy") and self.tick >= 18 and len(self.burned) >= 9:
            y, x = next(iter(self.case.frame(0)))
            if face[1] < x and y >= 7:
                top = min(p[0] for p in self.burned)
                if (
                    x >= self.exit[1] - 6
                    and self.value
                    and face[0] > top
                    and top < y
                    and self.home[face] > self.home[self.position]
                ):
                    return -1000
                if top <= 6 and y - top >= 3 and self.position[1] < x and face[0] >= 5:
                    d = steps(self.grid, face)
                    walk = d[self.position[0] * self.grid.cols + self.position[1]]
                    if (
                        walk + lift + face[0] + max(col for _, col in self.burned) - face[1] + 2
                        > 3 * top
                    ):
                        return -1000
        return base

    def actions(self, claimed=()):
        options = super().actions(claimed)
        if not self.plan_config.get("deploy"):
            return options
        chosen = []
        for a in options:
            if not a.slot:
                chosen.append(a)
                continue
            fee = self.costs[a.slot][1] - self.home[self.position]
            if a.slot not in self.case.incoming and fee * self.plan_config["min_rate"] > a.value:
                continue
            chosen.append(a)
        if not chosen:
            self.costs[None] = self.estimate(self.exit, 0)
            return [self.return_action()]
        return chosen

    def propose(self, policy, forbidden):
        a = self.goal
        t = self.tick
        seen = nearby(self.position, self.case.people[t])
        intent = forecast(self.case, t, seen) if seen else []
        if self.position == a.face:
            if (
                a.slot
                and seen
                and any(manhattan(self.position, p) <= 1 for p in intent[1])
                and self.position not in forbidden
            ):
                return self.position, "wait"
            return super().propose(policy, forbidden)
        path = straight(self.grid, self.position, a.face, self.heading)[2]
        # Take the adjacent parallel lane before the reservation layer
        # makes a yielding vehicle retreat all the way to the cross aisle.
        if (
            self.plan_config.get("deploy")
            and path[0] in self.neighbors
            and self.age
            and not self.cut
        ):
            for side in graph(self.grid)[self.position]:
                if side in self.neighbors or side in forbidden or side in self.front.halo:
                    continue
                if direction(self.position, side) % 2 == direction(self.position, path[0]) % 2:
                    continue
                if len(straight(self.grid, side, a.face, self.heading)[2]) <= len(path) + 1:
                    self.path = None
                    return side, "go" if a.slot else "home"
        if seen and not self.cut:
            obstacles = self.front.halo if a.slot else self.front.narrow
            plan, n = local_path(
                self.grid,
                self.position,
                a.face,
                self.heading,
                intent,
                obstacles,
                self.neighbors - {self.position}
                if self.age or not self.plan_config.get("deploy")
                else set(),
                self.plan_config["personal_space"],
                self.plan_config.get("deploy", False),
            )
            self.expanded += n
            self.replans += 1
            if plan and plan[0] not in forbidden:
                self.path = None
                if plan[0] != path[0]:
                    self.avoidance.append([t, self.number, seen, path[0], plan[0], plan])
                return plan[0], "wait" if plan[0] == self.position else ("go" if a.slot else "home")
        if (
            not a.slot
            and self.plan_config.get("deploy")
            and not self.cut
            and len(self.burned) >= 14
            and self.position[0] >= 4
        ):
            # Escape along the east edge while the direct northbound lane is at risk.
            y, x = self.position
            east = (y, x + 1)
            if (
                x < self.exit[1] - 1
                and x >= next(iter(self.case.frame(0)))[1]
                and east in graph(self.grid)[self.position]
                and east not in forbidden
                and east not in self.front.halo
                and east not in self.neighbors
                and self.home[east] < self.home[self.position]
                and any(col >= x - 4 and row < y for row, col in self.burned)
            ):
                self.path = None
                return east, "home"
        if not self.cut and path[0] not in forbidden and self.front.halo.isdisjoint(path):
            self.path = None
            return path[0], "go" if a.slot else "home"
        return super().propose(policy, forbidden)


class FlowDispatch(GateDispatch):
    def reward_state(self, r):
        return (
            super().reward_state(r)
            + 1.2 * r.delivered
            + 1.4 * r.filled
            - 0.55 * (r.busy + r.turn_cost)
            - 0.6 * r.waits
        )

    def assignment_features(self, r, actions, est, x):
        x = super().assignment_features(r, actions, est, x)
        people = r.case.people[r.tick]
        seen = [people[j] for j in nearby(r.position, people)]
        extra = []
        for a, (_, value, duration, _, _) in zip(actions, est):
            turns, need = r.costs[a.slot]
            path = straight(r.grid, r.position, a.face, r.heading)[2][:4]
            proximity = min((manhattan(p, q) for p in path for q in seen), default=4)
            pressure = max(0, (4 - proximity) / 4)
            fill = int(a.slot in r.case.incoming)
            extra.append(
                [
                    len(seen) / 5,
                    pressure,
                    fill * pressure,
                    turns / (1 + len(path)),
                    value / (duration + 10),
                    (a.value + fill * 10) / (6 + need + pressure * 3),
                ]
            )
        return np.column_stack((x, extra))

    def adjust_bids(self, r, actions, est, x, bids, distance):
        bids = super().adjust_bids(r, actions, est, x, bids, distance)
        for i, a in enumerate(actions):
            if a.slot:
                bids[i] += (
                    self.cfg["effort"] * (x[i, 83] - 0.24 * x[i, 81])
                    - self.cfg["traffic"] * x[i, 79]
                )
                if self.cfg.get("deploy"):
                    fill = a.slot in r.case.incoming
                    extra = max(0, r.costs[a.slot][1] - r.home[r.position])
                    if not fill:
                        bids[i] += self.cfg["yield_weight"] * (a.value / (10 + extra) - extra / 80)
                    elif r.mode == "queue":
                        _, value, duration, count, detour = est[i]
                        bids[i] += self.cfg["pair_weight"] * value / (15 + duration)
        return bids
