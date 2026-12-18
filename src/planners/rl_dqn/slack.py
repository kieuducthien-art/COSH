"""5AC.11. Price a pending pickup against a whole set of shortest escape routes.

All times are predictions from the current alarm and geometry. No sampled future
is available to the agent. The original guard remains available for detours.
"""

from src.planners.rl_dqn.escape import EscapeDispatch, CrossingEscape
from src.planners.rl_dqn.flow import straight, manhattan
from src.planners.rl_dqn.cadence import travel_ticks
from src.planners.rl_dqn.delivery import graph
from src.planners.rl_dqn.corridor import reverse_path
from src.simulation.steering import direction, change
from src.simulation.pedestrians import nearby


class SlackVehicle(CrossingEscape):
    def refresh(self):
        if self.last_tick == self.tick:
            return
        super().refresh()
        self.clear_cache = {}
        self.values = {}

    def deadline(self, q):
        """Estimated ticks before the current front or an explosive shelf reaches q."""
        if q in self.values:
            return self.values[q]
        d = int(self.front.field[q])
        eta = self.plan_config["rate11"] * d
        if self.rack_gap <= 10:
            gap = min(manhattan(s, q) for s in self.case.goods)
            eta = min(eta, max(0, self.rack_gap - 1) * 3.5 + max(0, gap - 2) * 4.7)
        if q[0] <= 2 and self.top <= 5 and q[1] <= self.origin[1] + 1:
            eta = min(eta, 4.0 * d)
        if q[1] >= self.exit[1] - 2 and self.gap <= 6 and q[0] >= self.origin[0] - 1:
            eta = min(eta, 3.8 * d)
        if q == self.exit:
            eta = 1e4
        elif d < 3:
            eta = -1e3
        self.values[q] = eta
        return eta

    def depart(self, q):
        """Latest departure via decreasing BFS levels. Recomputed at each tick."""
        if q == self.exit:
            return 1e4
        if q in self.clear_cache:
            return self.clear_cache[q]
        t = max(self.depart(z) for z in graph(self.grid)[q] if self.home[z] < self.home[q])
        slack = min(self.deadline(q), t - 0.74)
        self.clear_cache[q] = slack
        return slack

    def margin(self, face, lift):
        self.refresh()
        normal = super().margin(face, lift)
        h = self.home[face]
        active = self.goal and self.goal.slot and self.goal.face == face
        if not active and h >= 14:
            # A replacement order can strand a vehicle behind a closed aisle.
            if self.tick >= 9 and h >= 18 and face[0] > self.origin[0] and face[1] < self.origin[1]:
                return normal
            work = (
                travel_ticks(len(straight(self.grid, self.position, face, self.heading)[2])) + lift
            )
            finish = work + travel_ticks(h) + 3
            y, x = self.origin
            if face[1] < x and finish - travel_ticks(self.gap) > 3.65 * self.top:
                return normal
            if face[0] > y and finish - travel_ticks(y) > 3.7 * self.gap:
                return normal
            if self.rack_gap <= 7:
                for py, px in self.case.goods:
                    if face[1] < px and finish - travel_ticks(self.exit[1] - px) > 3.3 * (
                        self.rack_gap - 1 + max(0, py - 2)
                    ):
                        return normal
                    if face[0] > py and finish - travel_ticks(py) > 3.3 * (
                        self.rack_gap - 1 + max(0, self.exit[1] - px - 2)
                    ):
                        return normal
        return max(normal, self.new_margin(face, lift))

    def new_margin(self, face, lift):
        self.refresh()
        h = self.home[face]
        d = self.home[self.position]
        active = self.goal and self.goal.slot and self.goal.face == face
        if self.door < 6 or face in self.danger or h > 34 or self.distance_to_fire(face) < 3:
            return -1000
        if not active and (
            self.tick >= 28
            or self.tick >= 16
            and h >= d + 5
            or h > 23
            and self.tick >= 10
            and h >= d + 7
        ):
            return -1000
        y, x = self.origin
        if not active:
            if (
                self.tick > 7
                and self.rack_gap <= 6
                and any(
                    (sx >= self.exit[1] - 4 and face[0] > sy and h >= 14)
                    or (sy <= 4 and face[1] < sx and h >= 13)
                    for sy, sx in self.case.goods
                )
            ):
                return -1000
            if self.tick > 10 and self.gap <= 6 and face[0] > y and h >= d + 3 and h >= 16:
                return -1000
            if self.tick >= 10 and self.top <= 5 and face[1] < x and h >= d + 3 and h >= 15:
                return -1000
            if self.tick >= 17 and h > d + 2 and (face[0] > y or face[1] < x):
                return -1000
        out = straight(self.grid, self.position, face, self.heading)[2]
        work = travel_ticks(len(out)) + lift
        if (
            self.mode == "queue"
            and self.rack_gap <= 7
            and any(
                sy <= 4
                and face[1] < sx
                and work + travel_ticks(max(0, h + sx - self.exit[1])) + 2
                > 3.3 * (self.rack_gap - 1 + max(0, sy - 2))
                for sy, sx in self.case.goods
            )
        ):
            return -1000
        if self.tick + work + travel_ticks(h) > 53:
            return -1000
        remaining = self.depart(face) - work
        if remaining < self.plan_config["pad11"] - (2 if active else 0):
            return -1000
        if not all(self.deadline(z) > travel_ticks(i) for i, z in enumerate(out, 1)):
            alt = reverse_path(self.grid, self.position, face)
            if not alt or not all(self.deadline(z) > travel_ticks(i) for i, z in enumerate(alt, 1)):
                return -1000
        return max(2, remaining + 3)

    def home_step(self, p, h, blocked):
        opts = []
        for q in graph(self.grid)[p]:
            if self.home[q] >= self.home[p] or q in blocked:
                continue
            slack = self.depart(q)
            if slack < 0:
                continue
            head = direction(p, q)
            turns, _, _ = straight(self.grid, q, self.exit, head)
            pressure = max(0, 15 - slack)
            risk = max(0, 5 - int(self.front.field[q]))
            align = change(h, head) * 0.5 + turns
            close = any(manhattan(s, q) == 1 for s in self.case.people[self.tick + 1])
            opts.append((align + 0.35 * pressure + risk * 0.7 + 2 * close, q))
        return min(opts)[1] if opts else None

    def propose(self, policy, forbidden):
        self.refresh()
        if self.goal and not self.goal.slot and not self.cut and self.position != self.exit:
            q = self.home_step(self.position, self.heading, forbidden | self.neighbors)
            if q:
                p = self.position
                seen = nearby(p, self.case.people[self.tick])
                direct = straight(self.grid, p, self.exit, self.heading)[2][0]
                if seen and direct in forbidden and q != direct:
                    self.avoidance.append([self.tick, self.number, seen, direct, q, [q]])
                self.path = None
                return q, "home"
        return super().propose(policy, forbidden)

    def extra_step(self, mid, mode, blocked):
        result = super().extra_step(mid, mode, blocked)
        if result and mode == "home":
            q = self.home_step(mid, direction(self.position, mid), blocked)
            if (
                q
                and q not in self.danger
                and all(manhattan(q, p) > 1 for p in self.case.people[self.tick])
            ):
                return q
        return result


class SlackDispatch(EscapeDispatch):
    def adjust_bids(self, r, actions, est, x, bids, distance):
        score = super().adjust_bids(r, actions, est, x, bids, distance)
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            if r.mode == "queue":
                plan = r.plans[a.slot]
                if plan.tail:
                    score[i] += self.cfg["bonus11"] * len(plan.tail)
                    score[i] -= max(0, plan.detour - 16) * 0.28
                else:
                    score[i] -= self.cfg["disc11"] * max(0, a.home - 13)
                score[i] -= 0.7 * max(0, 8 - r.margins[a.slot])
        return score
