"""5AC. Local acceleration and observable chain risk for the three-vehicle controller."""

import numpy as np
from src.core.heuristics import manhattan
from src.planners.rl_dqn.flow import straight
from src.planners.rl_dqn.net_handoff import NetDispatch, ExitGuardVehicle
from src.simulation.pedestrians import nearby

POLICY = "5AC Double-DQN"


class SprintVehicle(ExitGuardVehicle):
    def __init__(self, *args):
        super().__init__(*args)
        self.boosts = {}
        self.armed = False

    def refresh(self):
        if self.last_tick == self.tick:
            return
        super().refresh()
        # Only the marked inventory and current observed front are known.
        self.rack_gap = min(
            (int(self.front.field[p]) for p in self.case.goods if p not in self.burned), default=100
        )
        self.danger = set()
        if self.rack_gap <= self.plan_config["trigger_ac"]:
            for y, x in self.case.goods:
                if (y, x) not in self.burned:
                    self.danger.update(
                        (y + i, x + j)
                        for i in range(-2, 3)
                        for j in range(-2, 3)
                        if abs(i) + abs(j) <= 2
                    )

    def margin(self, face, lift):
        self.refresh()
        if self.door <= 4 or self.distance_to_fire(face) < 3:
            return -1000
        _, _, out = straight(self.grid, self.position, face, self.heading)
        _, _, back = straight(self.grid, face, self.exit, None)
        work = len(out) + lift
        if self.plan_config.get("guard_ac"):
            # Reject deep diversions after leaving the dock. Count the time
            # already spent on the floor against the estimated return window.
            new = not self.goal or self.goal.face != face
            span = work + self.home[face]
            # Deep launches must clear the northern or eastern bottleneck
            # before a rapidly growing front reaches that boundary.
            if (
                new
                and face[1] < self.origin[1]
                and work + face[0] + self.right - face[1] > 4.15 * self.top
            ):
                return -1000
            if new and face[0] > self.origin[0] and span - self.origin[0] > 4.25 * self.gap:
                return -1000
            if new and self.tick >= 5 and self.home[face] > 24:
                return -1000
            if (
                new
                and self.home[face] > self.home[self.position] + 3
                and self.tick >= 11
                and self.home[face] > 19
            ):
                return -1000
            if (
                new
                and face[1] < self.origin[1]
                and self.top <= 5
                and work + face[0] + self.right - face[1] > 3.6 * self.top
            ):
                return -1000
            if new and self.rack_gap <= 10:
                for y, x in self.case.goods:
                    # A blast within two cells of a boundary can sever the entire return lane.
                    if (
                        (y <= 2 or y <= 4 and self.rack_gap <= 6)
                        and face[1] < x
                        and work + face[0] + x - face[1] > 3.6 * (self.rack_gap - 1)
                    ):
                        return -1000
                    if (
                        (x >= 117 or x >= 115 and self.rack_gap <= 6)
                        and face[0] > y
                        and span - y > 3.6 * (self.rack_gap - 1)
                    ):
                        return -1000
        if self.danger and not self.danger.isdisjoint(out + (face,) + back[:-1]):
            return -1000
        if (
            face[0] > self.origin[0]
            and self.gap <= 6
            and work + max(0, self.home[face] - self.origin[0]) > 3.6 * self.gap
        ):
            return -1000
        if self.danger and self.rack_gap <= 4:
            upper = min(p[0] for p in self.danger)
            right = max(p[1] for p in self.danger)
            if face[1] < right and upper <= 2 and work + self.home[face] > 16:
                return -1000
            if face[0] > self.origin[0] and right >= 116 and work + self.home[face] > 20:
                return -1000
        slack = self.forecast(face, lift)[0]
        if self.plan_config["witness_ac"]:
            return min(slack, super().margin(face, lift))
        if (
            self.top <= 4
            and face[1] < self.origin[1]
            and work + face[0] + self.right - face[1] > 4 * self.top
        ):
            return -1000
        return slack

    def egress(self, forbidden):
        """Search an observed safe corridor including the footprint of an imminent blast."""
        from heapq import heappop, heappush

        queue = [(0, 0, self.position, None)]
        best = {self.position: 0}
        limit = self.home[self.position] + 16
        field = self.front.field
        while queue:
            _, cost, p, first = heappop(queue)
            if cost > best[p]:
                continue
            if p == self.exit:
                return first
            for q in self.grid.get_neighbors(p):
                if q in self.burned or (not first and q in forbidden):
                    continue
                hazard = 0 if q == self.exit else max(0, 4 - int(field[q])) * 0.7
                if q in self.danger and q != self.exit:
                    hazard += 5 if self.rack_gap <= 3 else 1.2
                trial = cost + 1 + hazard + int(not first and q in self.neighbors) * 3
                if trial < best.get(q, float("inf")) and trial + self.home[q] <= limit + 15:
                    best[q] = trial
                    heappush(queue, (trial + self.home[q], trial, q, first or q))
        return None

    def propose(self, policy, forbidden):
        self.refresh()
        if self.goal and not self.goal.slot and self.position != self.exit:
            dest = self.egress(forbidden)
            if dest:
                self.path = None
                seen = nearby(self.position, self.case.people[self.tick])
                direct = straight(self.grid, self.position, self.exit, self.heading)[2][0]
                if seen and direct != dest and direct in forbidden:
                    self.avoidance.append([self.tick, self.number, seen, direct, dest, [dest]])
                return dest, "home"
        return super().propose(policy, forbidden)

    def extra_step(self, mid, mode, blocked):
        # Each completed pair has one ordinary and one accelerated tick.
        moving = mode in ("go", "home") and mid != self.position and self.goal is not None
        ready = self.armed
        self.armed = moving and not ready
        if not (ready and moving and self.plan_config["boost_ac"] and mid != self.goal.face):
            return None
        if self.mana < self.home[mid] + self.plan_config["buffer_ticks"] + 5:
            return None
        # The exploratory controller slowed anywhere inside the sensor radius.
        # Deployment checks both substeps instead, retaining the three-cell sensor.
        deployed = self.plan_config.get("guard_ac")
        visible = self.case.people[self.tick]
        if any(manhattan(p, mid) <= (1 if deployed else 3) for p in visible):
            return None
        path = straight(self.grid, mid, self.goal.face, None)[2]
        if (
            not path
            or (deployed and any(manhattan(p, path[0]) <= 1 for p in visible))
            or path[0] in blocked
            or path[0] in self.danger
            or self.distance_to_fire(path[0]) <= 1
        ):
            return None
        return path[0]


class SprintDispatch(NetDispatch):
    def reward_state(self, r):
        return (
            super().reward_state(r)
            - 4.2 * len(r.boosts)
            + 12 * r.delivered
            + 24 * r.filled
            - 110 * r.empty_count
        )

    def assignment_features(self, r, actions, est, x):
        x = super().assignment_features(r, actions, est, x)
        rows = []
        for i, a in enumerate(actions):
            duration = a.steps + a.home + a.lift
            rows.append(
                [
                    min(1, r.rack_gap / 10),
                    float(bool(r.danger)),
                    r.door / 18,
                    min(abs(r.gap), r.top) / 12,
                    duration / 70,
                    int(r.mode == "queue") * x[i, 148],
                    x[i, 168] * x[i, 178],
                    int(a.slot in r.case.incoming) / (1 + a.home / 12),
                ]
            )
        return np.column_stack((x, rows))

    def adjust_bids(self, r, actions, est, x, bids, distance):
        bids = super().adjust_bids(r, actions, est, x[:, :180], bids, distance)
        for i, a in enumerate(actions):
            if a.slot:
                fill = a.slot in r.case.incoming
                extra = max(1, r.costs[a.slot][1] - r.costs[None][1])
                bids[i] += self.cfg["yield_ac"] * (a.value + 10 * fill) / (extra + 6)
                if r.mode == "queue":
                    bids[i] += self.cfg["start_ac"] * x[i, 148] - self.cfg[
                        "exposure_ac"
                    ] * extra * (1 - x[i, 148])
                if fill:
                    bids[i] += self.cfg["fill_ac"] / (1 + a.home / 12)
        return bids
