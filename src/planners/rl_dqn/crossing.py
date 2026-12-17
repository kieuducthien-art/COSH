"""5R: estimate exposure along a return path and price nearby unclaimed stops."""

from dataclasses import replace
import numpy as np
from src.simulation.fleet import Vehicle
from src.simulation.replenishment import MixedVehicle
from src.planners.trip import HYBRID, PLANNERS
from src.core.heuristics import manhattan
from src.planners.rl_dqn.yielding import YieldDispatch, YieldVehicle
from src.planners.rl_dqn.flow import straight
from src.planners.rl_dqn.gate import GateVehicle

POLICY = "5R Double-DQN"


def escape_slack(fire, face, service, pace):
    """Time budget for the upper and right crossings along the two outer aisles.

    Crossing times include two ticks for a turn or a pedestrian. Pair each
    coordinate with its own distance from the aisle. Only use observed fire.
    """
    row, col = face
    up = min((pace * y - service - row - (x - col) - 2 for y, x in fire if x >= col), default=200)
    east = min(
        (
            pace * max(0, 118 - x) - service - (118 - col) - (row - y) - 2
            for y, x in fire
            if y <= row
        ),
        default=200,
    )
    return up, east


class CrossingVehicle(YieldVehicle):
    def actions(self, claimed=()):
        choices = super().actions(claimed)
        if (
            self.mode != "queue"
            or not self.plan_config.get("fill_window")
            or not self.case.incoming
            or self.tick > 30
        ):
            return choices
        # The four-tick service proxy in the original dispatch can discard
        # short putaways even with a clear return. Evaluate their actual faces.
        known = {a.slot for a in choices}
        for a in MixedVehicle.actions(self, claimed):
            if a.slot not in self.case.incoming or a.slot in known:
                continue
            offers = []
            for p in self.layout.faces(a.slot):
                steps = self.home[p]
                if steps > self.plan_config["fill_window"] or self.distance_to_fire(p) < 3:
                    continue
                need = self.estimate(p, a.lift)
                if need[1] > min(self.limit - self.tick, 200 - self.plan_config["buffer_ticks"]):
                    continue
                margin = self.margin(p, a.lift)
                if margin >= self.plan_config[
                    "fire_buffer"
                ] and steps + a.lift <= 6 * self.distance_to_fire(p):
                    offers.append((need[1], -margin, p, need))
            if offers:
                _, minus, p, need = min(offers)
                self.margins[a.slot] = -minus
                self.costs[a.slot] = need
                steps = self.home[p]
                choices = [b for b in choices if b.slot] + [
                    replace(
                        a,
                        face=p,
                        steps=steps,
                        home=steps,
                        fire=self.distance_to_fire(p),
                        slack=self.limit - self.tick - 2 * steps - a.lift,
                    )
                ]
        return choices

    def open_margin(self, face, lift, cfg):
        self.plan_config = {**cfg, "near_pace": cfg["open_pace"], "east": False}
        try:
            return GateVehicle.margin(self, face, lift)
        finally:
            self.plan_config = cfg

    def margin(self, face, lift):
        cfg = self.plan_config
        t = self.tick
        y, x = next(iter(self.case.frame(0)))
        top = min(r for r, _ in self.burned)
        right = max(c for _, c in self.burned)
        gap = self.exit[1] - right
        dist = self.distance_to_fire(self.exit)
        walk = len(straight(self.grid, self.position, face, self.heading)[2])
        service = walk + lift
        duration = service + self.home[face]
        growth = len(self.burned) - len(self.case.frame(max(0, t - 8)))
        rapid = growth >= 7 or (t >= 10 and len(self.burned) >= t)
        # If the time to the critical crossing is short, do not treat
        # all subsequent travel as time spent in the fire's path.
        up, east = escape_slack(self.burned, face, service, 4 if rapid else 5)
        west = face[1] < x
        south = face[0] > y
        extending = self.home[face] > self.home[self.position]
        if cfg.get("rescue"):
            # Reuse the conservative checks in closing corridors. In a clear
            # corridor check the observed flame by its own row and column.
            if t >= 5:
                starting = not self.goal or not self.goal.slot
                # A second departure can be riskier than the first even
                # when the gate itself has not begun to burn.
                if south and gap <= 7:
                    if (
                        t >= 12
                        and self.mode == "queue"
                        and face[0] >= y + 5
                        and (
                            (duration > 5 * gap and y >= 8 and gap <= 7)
                            or rapid
                            and top <= 4
                            and duration > 3 * gap
                        )
                    ):
                        return -1000
                    if face[0] >= y + 5 and top <= 3 and right > x and duration - y > 3 * gap:
                        return -1000
                if (
                    west
                    and t >= 15
                    and gap <= 6
                    and extending
                    and starting
                    and self.home[face] >= 22
                    and (self.value or top <= 6)
                ):
                    return -1000
                if west and gap <= 3 and y > top and face[0] >= y and duration > 3.5 * top:
                    return -1000
                if (
                    west
                    and top >= 7
                    and (gap >= 4 or top == y or face[0] < top)
                    and (not starting or not self.value or up >= 0)
                ):
                    return self.open_margin(face, lift, cfg)
                if (
                    face[1] > right + 1
                    and top >= 6
                    and gap >= 9
                    and dist >= 12
                    and self.distance_to_fire(face) >= 5
                ):
                    return self.open_margin(face, lift, cfg)
                if (
                    not starting
                    and service <= 5
                    and dist >= 10
                    and self.distance_to_fire(face) >= 5
                ):
                    if (face[0] < top and top >= 5 and up >= 0) or (
                        face[1] > right and gap >= 8 and east >= 0
                    ):
                        return self.open_margin(face, lift, cfg)
            return super().margin(face, lift)
        elif t >= 6:
            if (
                west
                and up < 0
                and (top <= 4 and right > x or y - top >= 3 or rapid and top <= 6 or gap <= 4)
            ):
                return -1000
            if west and t >= 16 and extending and up < 4 and (self.value or rapid or top <= 5):
                return -1000
            if (
                south
                and face[0] >= y + 6
                and east < 0
                and (gap <= 6 or right - x >= 3 and rapid or top <= 2 and right > x)
            ):
                return -1000
            if dist <= 8 or gap <= 5 and top <= 5 or top <= 3 and rapid:
                return super().margin(face, lift)
        # The legacy check still validates both directions, the remaining
        # lift time, and all alternate shortest-path witnesses.
        on_side = (face[1] > right and self.position[1] > right) or (
            face[0] < top and self.position[0] < top
        )
        pace = cfg["near_pace"]
        if dist >= 9 and self.distance_to_fire(face) >= 4 and (not rapid or on_side):
            pace = cfg["cross_pace"]
        self.plan_config = {**cfg, "near_pace": pace, "east": False}
        try:
            return GateVehicle.margin(self, face, lift)
        finally:
            self.plan_config = cfg


class CrossingDispatch(YieldDispatch):
    def step(self, case, t, fleet, live, entering):
        if self.cfg.get("other_face") and 0 < t < case.limit:
            self.front.observe(t, case.frame(t))
            for r in live:
                a = r.goal
                if not a or not a.slot or r.lifting or r.distance_to_fire(r.position) <= 2:
                    continue
                if r.margin(a.face, a.lift) >= self.cfg["fire_buffer"]:
                    continue
                walk = len(straight(r.grid, r.position, a.face, r.heading)[2])
                options = []
                for p in r.layout.faces(a.slot):
                    if p == a.face or r.distance_to_fire(p) < 4:
                        continue
                    steps = len(straight(r.grid, r.position, p, r.heading)[2])
                    cost = r.estimate(p, a.lift)[1]
                    if (
                        cost > min(r.limit - t, r.mana - self.cfg["buffer_ticks"])
                        or steps > walk + 2
                    ):
                        continue
                    if steps + a.lift > 4 * r.distance_to_fire(p):
                        continue
                    slack = r.margin(p, a.lift)
                    if slack >= max(6, self.cfg["fire_buffer"]):
                        options.append((cost, -slack, steps, p))
                if options:
                    _, _, steps, p = min(options)
                    revised = replace(
                        a,
                        face=p,
                        steps=steps,
                        home=r.home[p],
                        fire=r.distance_to_fire(p),
                        slack=r.limit - t - steps - a.lift - r.home[p],
                    )
                    # This is still the same reserved order, including any
                    # carton already loaded at the dock.
                    Vehicle.assign(r, revised, PLANNERS[HYBRID])
                    if not hasattr(self, "changes"):
                        self.changes = []
                    self.changes.append([t, r.number, a.face, p])
        super().step(case, t, fleet, live, entering)

    def reward_state(self, r):
        return (
            4 * r.delivered
            + 3.4 * r.filled
            - 1.08 * (r.busy + r.turn_cost)
            - 0.5 * r.waits
            - 900 * (r.mode in ("burn", "off", "empty"))
        )

    def assignment_features(self, r, actions, est, x):
        base = super().assignment_features(r, actions, est, x)
        extra = []
        for a in actions:
            up, east = escape_slack(r.burned, a.face, a.steps + a.lift, 5)
            fill = a.slot in r.case.incoming
            peers = min([manhattan(a.face, p) for p in self.peers] + [40])
            # Measure stop value by the additional walk on the return leg.
            bonus = 0.0
            for b in actions:
                if b.slot == a.slot or b.slot not in r.case.items:
                    continue
                increment = max(0, manhattan(a.face, b.face) + b.home - a.home) + b.lift
                bonus = max(bonus, b.value / (8 + increment))
            turns, need = r.costs[a.slot]
            extra.append(
                [
                    np.clip(up / 40, -1, 1),
                    np.clip(east / 40, -1, 1),
                    peers / 40,
                    bonus / 5,
                    fill * bonus / 5,
                    turns / (5 + need),
                    a.value / (10 + need),
                    min(1, r.margins.get(a.slot, 0) / (need + 1)),
                ]
            )
        return np.column_stack((base, extra))

    def adjust_bids(self, r, actions, est, x, bids, distance):
        bids = super().adjust_bids(r, actions, est, x, bids, distance)
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            fill = a.slot in r.case.incoming
            bids[i] += self.cfg["backhaul"] * (x[i, 95] + x[i, 96])
            bids[i] += self.cfg["dispatch_rate"] * (x[i, 98] - x[i, 97])
            if r.mode == "queue":
                bids[i] += self.cfg["space"] * min(x[i, 94] * 4, 1)
                bids[i] += self.cfg["fill_first"] * fill
        return bids
