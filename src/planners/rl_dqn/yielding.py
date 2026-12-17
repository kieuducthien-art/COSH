"""5Q: conditional return margins, short baskets and learned routing bids."""

import numpy as np
from src.planners.rl_dqn.flow import FlowVehicle, FlowDispatch, straight
from src.planners.rl_dqn.gate import GateVehicle
from src.core.heuristics import manhattan

POLICY = "5Q Double-DQN"


class YieldVehicle(FlowVehicle):
    def margin(self, face, lift):
        """Use 5P at bottlenecks. Price a second, dock-side return away from the fire."""
        cfg = self.plan_config
        y, x = next(iter(self.case.frame(0)))
        t = self.tick
        east = max(c for _, c in self.burned)
        top = min(r for r, _ in self.burned)
        door = self.distance_to_fire(self.exit)
        d = self.distance_to_fire(face)
        # A short visit that never crosses the fire front can still be
        # completed safely after the older whole-trip time window expires.
        out = straight(self.grid, self.position, face, self.heading)[2]
        travel = len(out) + lift
        duration = travel + self.home[face]
        north = face[0] < top and self.position[0] < top
        side = face[1] > east and self.position[1] > east
        pace = cfg["near_pace"]
        if cfg.get("frontier") and t >= 8:
            # Reassignment after a stockout can turn a short trip on the
            # dock side into a crossing of the upper evacuation lane.
            if top <= 4 and face[1] < x <= self.position[1] and east > x:
                if travel + face[0] + east - face[1] + 2 > 4 * top:
                    return -1000
            # A long extension down the eastern aisle leaves the return
            # exposed if the front is already advancing sideways.
            if (
                face[0] >= y + 10
                and east - x >= 3
                and self.exit[1] - east <= 8
                and len(self.burned) >= t
                and duration - y > 3.5 * (self.exit[1] - east)
            ):
                return -1000
        if (
            cfg.get("finish_local")
            and not (self.value and face[1] < x and self.home[face] > self.home[self.position])
            and self.mode != "queue"
            and travel <= cfg["finish_local"]
            and d >= 4
            and door >= 9
        ):
            # Completing this stop costs only a few ticks before escape.
            # Test clearance against each burning cell along the projected return,
            # not a rectangle linking unrelated extrema of the fire.
            back = straight(self.grid, face, self.exit, self.heading)[2]
            witness = out + (face,) * lift + back[:-1]
            window = min(
                (
                    cfg["clearance_rate"] * int(self.front.field[p]) - i
                    for i, p in enumerate(witness, 1)
                ),
                default=0,
            )
            if window >= 5 and (
                (face[1] > east and self.exit[1] - east >= 7 and (top >= 3 or face[0] < 18))
                or (face[0] < top and top >= 5 and self.exit[1] - east >= 5)
            ):
                return window
        if cfg.get("frontier"):
            # For a trip behind the front the critical event is crossing back
            # to the dock side. Evaluate that time, not the entire trip.
            east_gap = self.exit[1] - east
            growth = len(self.burned) - len(self.case.frame(max(0, t - 8)))
            moving = growth >= 6 or east - x >= 3 or y - top >= 3
            # Avoid a false alarm from joining remote extremes of the front.
            # Check the actual time to each projected crossing column.
            if cfg.get("profile_lane") and face[1] < x and t >= 5 and top >= 4 and east_gap >= 5:
                critical = min(
                    (
                        4 * row - (travel + face[0] + abs(col - face[1]) + 2)
                        for row, col in self.burned
                        if col >= face[1]
                    ),
                    default=0,
                )
                if critical >= 0 and self.home[face] <= self.home[self.position] + 2:
                    return GateVehicle.margin(self, face, lift)
            if face[1] < east and t >= 5:
                cross = travel + face[0] + east - face[1] + 2
                if (
                    (top <= 6 and self.exit[1] - x <= 6 or east_gap <= 3 and face[0] >= y)
                    and (top < y or len(self.burned) >= 3)
                    and cross > (4 if t < 10 else 3.5) * max(top, 1)
                ):
                    return -1000
                if self.exit[1] - x <= 6 and east > x and top <= 5 and t >= 10 and cross >= 3 * top:
                    return -1000
                if (
                    t >= 16
                    and face[1] < x
                    and y - top >= 3
                    and top <= 6
                    and cross > 3 * top
                    and (
                        face[0] >= 5
                        and self.position[1] < x
                        and self.home[face] > self.home[self.position]
                        or len(self.burned) >= t
                    )
                ):
                    return -1000
                if (
                    t >= 14
                    and face[1] < x
                    and self.home[face] > max(28, self.home[self.position])
                    and len(self.burned) * 2 >= t
                    and cross > 4.75 * top
                ):
                    return -1000
            if face[1] < x and top < y and t >= 9:
                cross = travel + face[0] + east - face[1] + 2
                if (
                    top <= 4
                    and moving
                    and cross > 3.5 * top
                    and (face[0] <= 5 or self.position[0] <= top or door <= 11)
                ):
                    return -1000
                if (
                    self.position[1] >= x
                    and self.position[0] >= y
                    and face[0] >= y
                    and (growth >= 4 or east_gap <= 6)
                    and cross > 4 * top
                ):
                    return -1000
                if (
                    self.value
                    and self.home[face] > self.home[self.position]
                    and top <= 6
                    and east_gap <= 6
                    and cross > 3.5 * top
                ):
                    return -1000
            if (
                face[0] > y
                and y <= 5
                and self.exit[1] - x <= 6
                and duration > 4 * (self.exit[1] - x)
                and (east > x or top < y)
            ):
                return -1000
            if (
                self.value
                and face[1] < x
                and t >= 19
                and top <= 6
                and top < y
                and self.home[face] > max(22, self.home[self.position])
                and cross > 3 * top
            ):
                return -1000
            if face[0] > y and t >= 6:
                neck = self.distance_to_fire((1, self.exit[1] - 1))
                if (
                    y <= 5
                    and (east_gap <= 7 or top <= 1 and east > x)
                    and face[0] >= max(10, y + 6)
                    and duration > 3.5 * neck
                    and (growth >= 6 or top < y)
                    and (east_gap <= 6 or face[0] >= 24)
                ):
                    return -1000
                if top <= 2 and east_gap <= 5 and duration > 2 * neck and east > x:
                    return -1000
                if (
                    y <= 5
                    and self.exit[1] - x <= 8
                    and face[0] >= 20
                    and duration > 4 * (self.exit[1] - x)
                ):
                    return -1000
                if (
                    y <= 6
                    and top <= 4
                    and east_gap <= 6
                    and duration > 3.75 * neck
                    and face[0] >= y + 6
                    and moving
                ):
                    return -1000
                if (
                    growth >= 6
                    and east - x >= 2
                    and duration - y > 2.75 * east_gap
                    and east_gap <= 5
                    and face[0] >= y + 5
                ):
                    return -1000
                if (
                    face[0] >= y + 12
                    and top <= 5
                    and east_gap <= 8
                    and east - x >= 2
                    and face[1] <= east + 2
                    and duration - y > 3 * east_gap
                ):
                    return -1000
                if (
                    t >= 10
                    and d <= 4
                    and face[1] <= east
                    and (top == 0 or east - x >= 3 and growth >= 5)
                ):
                    return -1000
            if (
                self.mode == "queue"
                and face[1] < x
                and y <= 5
                and self.exit[1] - x <= 6
                and duration > 4 * y
            ):
                return -1000
            if (
                self.mode == "queue"
                and t >= 25
                and east_gap <= 6
                and growth >= 10
                and duration > 3 * east_gap
            ):
                return -1000
            # Protect a short lift already in progress if it has a clear
            # route to the dock. Avoid launching into a rapidly shrinking gap.
            pace = (
                cfg["window_pace"]
                if door >= 9
                and d >= 4
                and (
                    not moving
                    or side
                    or north
                    or (cfg.get("profile_lane") and travel <= 5 and top >= 5 and east_gap >= 5)
                )
                else cfg["near_pace"]
            )
            self.plan_config = {**cfg, "near_pace": pace, "east": False}
            try:
                return GateVehicle.margin(self, face, lift)
            finally:
                self.plan_config = cfg
        if (side or north) and door >= 9 and d >= 4 and len(self.burned) < max(8, t):
            pace = max(pace, cfg["window_pace"])
        self.plan_config = {**cfg, "near_pace": pace, "east": False}
        try:
            normal = GateVehicle.margin(self, face, lift)
            if normal < cfg["fire_buffer"]:
                return normal
            if t < 6:
                return normal
            if (side or north) and duration <= min(24, 3 * (door - 2)) and d >= 4 and door >= 8:
                return normal
            # Recheck both ends of the narrow return passage. Avoid crossing
            # to the far side of a fire whose front is moving rapidly.
            cross = travel + face[0] + max(0, east - face[1]) + 2
            if face[1] < x and top < y and top <= 5 and cross > 4 * top and self.position[1] >= x:
                return -1000
            if (
                face[0] > y
                and self.exit[1] - east <= 5
                and top < y
                and duration - y > 3 * (self.exit[1] - east)
            ):
                return -1000
            if side and east <= self.exit[1] - 9 and top >= 3 and door >= 12 and d >= 5:
                return normal
            if north and top >= 6 and door >= 13 and d >= 4 and travel <= 3 * d:
                return normal
            return super().margin(face, lift)
        finally:
            self.plan_config = cfg

    def on_return(self, a):
        return (
            a.slot in self.case.items
            and a.steps + a.lift + a.home <= self.home[self.position] + self.plan_config["detour"]
            and self.margins[a.slot] >= 6
        )

    def actions(self, claimed=()):
        choices = super().actions(claimed)
        if getattr(self, "intercept", -1) == self.tick:
            return [a for a in choices if not a.slot or self.on_return(a)] or [self.return_action()]
        if not choices or self.mode != "queue":
            return choices
        cfg = self.plan_config
        # Discard low-value solo departures. A co-located pickup may justify
        # the same trip when its extra cost is only a few steps.
        valid = []
        for a in choices:
            if (
                cfg.get("frontier")
                and a.slot
                and self.margins[a.slot] < cfg["slack"]
                and self.costs[a.slot][1] > 28
            ):
                continue
            if cfg.get("depart") and a.slot in self.case.items:
                y, x = next(iter(self.case.frame(0)))
                if (
                    a.face[1] < x
                    and a.home > 16
                    and a.steps + a.lift + a.face[0] + x - a.face[1] > cfg["depart"] * y + 2
                ):
                    continue
                if (
                    a.face[0] > y
                    and a.home >= 18
                    and a.steps + a.lift + a.home - y > cfg["depart"] * (self.exit[1] - x) + 3
                ):
                    continue
            if a.slot in self.case.items:
                bonus = max(
                    (
                        b.value
                        for b in choices
                        if b.slot in self.case.items
                        and b.slot != a.slot
                        and manhattan(a.face, b.face) <= 4
                    ),
                    default=0,
                )
                if a.value + 0.45 * bonus < cfg["launch_cost"] * self.costs[a.slot][1]:
                    continue
            valid.append(a)
        if not valid:
            self.costs[None] = self.estimate(self.exit, 0)
            return [self.return_action()]
        return valid


class YieldDispatch(FlowDispatch):
    def step(self, case, t, fleet, live, entering):
        if self.cfg.get("detour") and 0 < t < case.limit:
            self.front.observe(t, case.frame(t))
            taken = {r.goal.slot for r in live if r.goal and r.goal.slot}
            for r in live:
                if (
                    r.mode != "home"
                    or not r.goal
                    or r.goal.slot
                    or r.parcel
                    or r.cut
                    or r in self.retiring
                    or r.home[r.position] < 6
                    or not r.run.pick.basket.free
                    or r.distance_to_fire(r.exit) < 8
                    or getattr(r, "retried", False)
                ):
                    continue
                # Offer at most one additional stop, only if it is cheap on the way back.
                if any(r.on_return(a) for a in r.actions(taken)):
                    r.intercept = t
                    r.retried = True
                    r.release()
        super().step(case, t, fleet, live, entering)

    def reward_state(self, r):
        # Do not pay for cargo still aboard a vehicle.
        return (
            4 * r.delivered
            + 2.5 * r.filled
            - 0.88 * (r.busy + r.turn_cost)
            - 0.75 * r.waits
            - 700 * (r.mode in ("burn", "off", "empty"))
        )

    def assignment_features(self, r, actions, est, x):
        base = super().assignment_features(r, actions, est, x)
        east = max((c for _, c in r.burned), default=-1)
        top = min((y for y, _ in r.burned), default=r.grid.rows)
        extra = []
        for a, (_, value, cost, count, detour) in zip(actions, est):
            turns, need = r.costs[a.slot]
            add = max(0, need - r.home[r.position])
            fill = a.slot in r.case.incoming
            close = max(
                (
                    b.value / (6 + manhattan(a.face, b.face) + b.lift)
                    for b in actions
                    if b.slot in r.case.items and b.slot != a.slot
                ),
                default=0,
            )
            extra.append(
                [
                    int(a.face[1] > east),
                    int(a.face[0] < top),
                    a.value / (10 + add),
                    max(0, a.home - r.home[r.position]) / 40,
                    close / 5,
                    fill * close / 5,
                    (value - 20 * fill) / (10 + cost),
                    int(a.slot is not None) * r.value / (25 + add),
                ]
            )
        return np.column_stack((base, extra))

    def adjust_bids(self, r, actions, est, x, bids, distance):
        bids = super().adjust_bids(r, actions, est, x, bids, distance)
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            fill = a.slot in r.case.incoming
            extra = max(0, r.costs[a.slot][1] - r.home[r.position])
            bids[i] += self.cfg["cluster"] * (x[i, 88] + x[i, 89] + 0.3 * x[i, 90])
            bids[i] += self.cfg["dock_side"] * (x[i, 84] + x[i, 85])
            if not fill:
                bids[i] += self.cfg["premium"] * (a.value / 35 - extra / 90)
        return bids
