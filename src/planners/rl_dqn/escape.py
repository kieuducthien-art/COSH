"""5AC.10. Check approach, lift and escape on the current fire field."""

import numpy as np
from src.planners.rl_dqn.boundary import BoundaryVehicle, BoundaryDispatch
from src.planners.rl_dqn.corridor import reverse_path
from src.planners.rl_dqn.cadence import travel_ticks
from src.planners.rl_dqn.flow import straight
from src.core.heuristics import manhattan
from src.simulation.pedestrians import nearby
from src.simulation.steering import direction, change
from heapq import heappop, heappush


class EscapeVehicle(BoundaryVehicle):
    def propose(self, policy, forbidden):
        self.refresh()
        a = self.goal
        p = self.position
        if not a or a.slot or p == a.face:
            return super().propose(policy, forbidden)
        path = straight(self.grid, p, self.exit, self.heading)[2]

        def clear(cell):
            if cell == self.exit:
                return 10
            gap = int(self.front.field[cell])
            if self.rack_gap < 7:
                gap = min(
                    gap,
                    self.rack_gap
                    - 1
                    + max(0, min(manhattan(cell, s) for s in self.case.goods) - 2),
                )
            return gap

        if self.home[p] <= 7 or all(
            clear(z) >= 4 + travel_ticks(i) // 6 for i, z in enumerate(path, 1)
        ):
            return super().propose(policy, forbidden)
        heap = [(0, 0, p, self.heading, 0, None)]
        best = {p: 0}
        while heap:
            _, cost, u, h, i, first = heappop(heap)
            if u == self.exit:
                self.path = None
                seen = nearby(p, self.case.people[self.tick])
                if seen and path[0] in forbidden and first != path[0]:
                    self.avoidance.append([self.tick, self.number, seen, path[0], first, [first]])
                return first, "home"
            if cost > best[u]:
                continue
            for z in self.grid.get_neighbors(u):
                if z in self.burned or not first and z in forbidden:
                    continue
                direction1 = direction(u, z)
                danger = max(0, 3.7 + travel_ticks(i + 1) / 6 - clear(z))
                trial = (
                    cost
                    + 1
                    + 0.4 * change(h, direction1)
                    + 0.8 * danger**2
                    + 4 * (not first and z in self.neighbors)
                )
                if trial < best.get(z, 1e5) and trial + self.home[z] < self.home[p] + 30:
                    best[z] = trial
                    heappush(heap, (trial + self.home[z], trial, z, direction1, i + 1, first or z))
        return super().propose(policy, forbidden)

    def extra_step(self, mid, mode, blocked):
        q = super().extra_step(mid, mode, blocked)
        if q and mode == "home" and self.home[mid] >= 6:
            h = direction(self.position, mid)
            options = [
                s
                for s in self.grid.get_neighbors(mid)
                if self.home[s] < self.home[mid]
                and s not in blocked
                and s not in self.danger
                and self.distance_to_fire(s) > 2
                and all(manhattan(s, p) > 1 for p in self.case.people[self.tick])
            ]
            if options:
                return max(
                    options,
                    key=lambda s: (
                        min(6, self.distance_to_fire(s)) - 0.5 * change(h, direction(mid, s))
                    ),
                )
        return q

    def margin(self, face, lift):
        self.refresh()
        cfg = self.plan_config
        home = self.home[face]
        active = self.goal and self.goal.slot and self.goal.face == face
        old = super().margin(face, lift)
        y, x = self.origin
        if (
            not active
            and self.rack_gap <= 5
            and self.tick > 5
            and home >= 14
            and any(py <= 4 and face[1] < px for py, px in self.case.goods)
        ):
            return -1000
        if old >= 2:
            return old
        if self.door < 7 or home > 32 or self.distance_to_fire(face) < 3 or face in self.danger:
            return old
        if not active and (
            self.tick >= 29
            or self.tick >= 14
            and home > self.home[self.position] + 8
            or self.tick >= 21
            and home > self.home[self.position]
        ):
            return old
        y, x = self.origin
        if not active and self.rack_gap <= 6 and self.tick >= 5:
            if any(
                (py <= 4 and face[1] < px and home >= 14)
                or (px >= 115 and face[0] > py and home >= 16)
                for py, px in self.case.goods
            ):
                return old
        if face[1] < x and self.top <= 5 and home >= 16 and not active:
            return old
        if face[0] > y and self.gap <= 6 and home >= 17 and not active:
            return old
        path = straight(self.grid, self.position, face, self.heading)[2]
        if len(path) > 34:
            return old
        f = self.front.field
        if not self.danger.isdisjoint(path) or any(f[p] < 3 for p in path):
            return old
        e = travel_ticks(len(path)) + lift
        remaining = [p for p in self.case.goods if p not in self.burned]
        rate = cfg["rate10"] + (1.7 if active else 0)
        if (
            face[1] < x
            and self.top <= 6
            and face[0] <= y
            and e + travel_ticks(max(0, home - self.gap)) + 2 > 3.8 * self.top
        ):
            return old
        if (
            face[0] > y
            and self.gap <= 6
            and face[1] >= x
            and e + travel_ticks(max(0, home - y)) + 2 > 3.8 * self.gap
        ):
            return old

        def safe(p, t):
            if p == self.exit:
                return True
            d = f[p]
            if d < 3 or rate * d < t + 2:
                return False
            if self.rack_gap <= 10:
                for s in remaining:
                    gap = max(0, manhattan(p, s) - 2)
                    if (
                        (3.9 if gap <= 3 else rate) * (self.rack_gap - 1 + gap) < t + 3
                        or not gap
                        and self.rack_gap <= 5
                    ):
                        return False
            return True

        if not safe(face, e) or any(not safe(p, travel_ticks(i)) for i, p in enumerate(path, 1)):
            return old
        for back in (
            straight(self.grid, face, self.exit, None)[2],
            reverse_path(self.grid, face, self.exit),
        ):
            if back and all(safe(p, e + travel_ticks(i)) for i, p in enumerate(back, 1)):
                return 14
        return old


class EscapeDispatch(BoundaryDispatch):
    def assignment_features(self, r, actions, est, x):
        prior = super().assignment_features(r, actions, est, x)
        extra = np.zeros((len(actions), 12))
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            path = straight(r.grid, a.face, r.exit, None)[2]
            done = travel_ticks(a.steps) + a.lift
            base = r.costs[None][1]
            delta = r.costs[a.slot][1] - base
            gap = min(
                (
                    5 * int(r.front.field[z]) - done - travel_ticks(k)
                    for k, z in enumerate(path, 1)
                    if z != r.exit
                ),
                default=40,
            )
            cluster = min((manhattan(z, s) for s in r.case.goods for z in path), default=40)
            north = done + travel_ticks(max(0, a.home - r.gap))
            east = done + travel_ticks(max(0, a.home - r.origin[0]))
            planned = r.plans[a.slot]
            gain = sum(r.case.items[q][1] for q in planned.tail)
            extra[i] = [
                min(1, base / 50),
                delta / 70,
                np.clip(gap / 40, -1, 1),
                min(1, cluster / 8),
                float(cluster <= 2 and r.rack_gap <= 6),
                float(a.face[1] < r.origin[1]) * min(2, north / (4 * max(1, r.top))),
                float(a.face[0] > r.origin[0]) * min(2, east / (4 * max(1, r.gap))),
                gain / 100,
                float(not planned.tail and a.slot in r.case.incoming),
                float(r.mode == "queue" and a.home >= 16 and not planned.tail),
                float(a.slot in r.intended),
                float(r.tick > 8 and a.home > r.home[r.position]),
            ]
        return np.column_stack((prior, extra))

    def reward_state(self, r):
        energy = r.busy + r.turn_cost + len(r.boosts)
        return (
            36 * r.delivered
            + 87 * r.filled
            + 96 * r.extra_units
            - 34 * energy
            - 525 * r.empty_count
            - 16000 * (r.mode in ("burn", "off", "empty"))
        )

    def adjust_bids(self, r, actions, est, x, bids, distance):
        result = super().adjust_bids(r, actions, est, x, bids, distance)
        cfg = self.cfg
        for i, j in enumerate(actions):
            if not j.slot:
                continue
            if r.mode == "queue":
                if not r.case.incoming and not r.plans[j.slot].tail:
                    result[i] -= max(0, (j.home - 19) * 0.4)
            else:
                result[i] += cfg["extra10"]
        return result


class GuardedEscape(EscapeVehicle):
    """Recheck the deadline even if an earlier rule would retain an active job."""

    def margin(self, face, lift):
        self.refresh()
        home = self.home[face]
        y, x = self.origin
        if home >= 16:
            path = straight(self.grid, self.position, face, self.heading)[2]
            finish = self.tick + travel_ticks(len(path)) + lift + travel_ticks(home)
            if finish > 53 or (
                self.tick >= 6
                and home >= 24
                and self.home[self.position] <= 12
                and face[0] > y
                and face[1] < x
            ):
                return -1000
            if face[1] < x and face[0] > y and max(self.top, self.gap) <= 5:
                return -1000
        return super().margin(face, lift)


class CrossingEscape(GuardedEscape):
    """A second outbound leg must not cross a closing east aisle after a late launch."""

    def margin(self, face, lift):
        self.refresh()
        active = self.goal and self.goal.slot and self.goal.face == face
        if (
            not active
            and self.tick >= 24
            and self.gap <= 5
            and face[0] > self.origin[0]
            and self.home[face] >= 12
            and self.home[face] > self.home[self.position]
        ):
            return -1000
        return super().margin(face, lift)
