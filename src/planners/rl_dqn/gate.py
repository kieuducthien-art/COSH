"""5O: short, low-steering missions while a fire approaches the only door."""

import numpy as np
from src.planners.rl_dqn.eco import EcoVehicle, EcoDispatch, itinerary
from src.planners.rl_dqn.delivery import path_to

POLICY = "5O Double-DQN"


class GateVehicle(EcoVehicle):
    def margin(self, face, lift):
        cfg = self.plan_config
        # On the dock side check short extensions against the current front.
        if (
            cfg.get("east")
            and self.distance_to_fire(self.exit) >= 12
            and self.mode != "queue"
            and self.tick >= 5
            and not getattr(self, "fast_front", False)
            and face[1] > max(x for _, x in self.burned)
            and self.distance_to_fire(face) >= 5
        ):
            self.plan_config = {**cfg, "near_pace": 7}
        try:
            margin = super().margin(face, lift)
        finally:
            self.plan_config = cfg
        if margin < self.plan_config["fire_buffer"]:
            return margin
        # The final approach is via row 0. A fire running up the last
        # aisle can cut the entire western half even before the dock burns.
        door = self.exit[1]
        if self.tick >= 8 and face[1] <= door - 4 and self.distance_to_fire(self.exit) <= 10:
            y0, x0 = next(iter(self.case.frame(0)))
            if x0 >= door - self.plan_config.get("gate_width", 6):
                height = min(y for y, x in self.burned)
                if height <= 6 and y0 > height and len(self.burned) >= 4:
                    remaining = (
                        len(path_to(self.grid, self.position, face)) + lift + self.home[face]
                    )
                    if remaining > 3 * height:
                        return -1000
        # Do not extend a loaded trip from behind a nearby ignition point.
        if (
            self.plan_config.get("patience")
            and self.value
            and self.tick >= 22
            and self.distance_to_fire(self.position) <= 4
        ):
            y, x = next(iter(self.case.frame(0)))
            if (
                self.position[0] > y
                and self.position[1] >= x
                and self.home[face] > self.home[self.position]
                and face[1] <= x
            ):
                return -1000
        if self.plan_config.get("patience") and self.tick >= 12 and len(self.burned) >= 5:
            # Avoid a diagonal detour around the far side of a widening fire.
            y, x = next(iter(self.case.frame(0)))
            # The upper aisle can close behind an outbound robot even when
            # its target remains far from the fire. Bound the time until it
            # can cross back to the dock side of the spreading front.
            if (
                self.mode == "go"
                and self.position[0] == 0
                and not self.parcel
                and face[0] <= 3
                and face[1] <= x - 9
                and len(self.burned) * 4 >= 3 * self.tick
            ):
                top = min(row for row, _ in self.burned)
                if top <= 6 and y - top >= 3:
                    cross = max(col for _, col in self.burned) - face[1] + face[0]
                    if len(path_to(self.grid, self.position, face)) + lift + cross + 2 > 3 * top:
                        return -1000
            if (
                len(self.burned) >= 18
                and self.position[1] < x
                and face[1] < x
                and min(row for row, _ in self.burned) <= 5
                and self.tick >= 30
                and self.distance_to_fire(face) <= 6
            ):
                return -1000
            # Growth faster than a cell per tick can trap a vehicle west
            # of the front even while the top row is still open.
            if (
                len(self.burned) >= max(20, self.tick)
                and self.position[1] < x
                and face[1] < min(col for _, col in self.burned) <= self.position[1]
                and face[0] >= self.position[0]
                and self.distance_to_fire(face) <= 6
                and min(row for row, _ in self.burned) <= 7
                and self.home[face] > self.home[self.position]
            ):
                return -1000
            if face[1] < x and face[0] > y + 2 and self.value and self.tick >= 22:
                top = min(row for row, col in self.burned)
                if (
                    top <= y - 2
                    and self.home[face] > max(34, 6 * top)
                    and self.home[self.position] < self.home[face]
                ):
                    return -1000
            if face[1] < x and face[0] <= y and self.tick >= 22 and self.home[face] > 23:
                height = min(row for row, col in self.burned)
                if (
                    height <= min(y - 2, 4)
                    and self.position[1] <= x
                    and face[1] <= self.position[1]
                    and self.trips + len(self.fill_positions) > 0
                ):
                    remaining = (
                        len(path_to(self.grid, self.position, face)) + lift + self.home[face]
                    )
                    if remaining > 6 * height:
                        return -1000
        return margin

    def propose(self, policy, forbidden):
        a = self.goal
        # When escaping north of a spreading fire, take the eastern branch
        # of a shortest path early, before the front reaches the upper aisles.
        if (
            not a.slot
            and self.plan_config.get("lane")
            and self.position != self.exit
            and len(self.burned) >= 10
        ):
            y, x = self.position
            if (
                y >= 2
                and 0 < x - max(col for _, col in self.burned) <= 5
                and min(row for row, _ in self.burned) < y
            ):
                east = (y, x + 1)
                if (
                    east not in forbidden
                    and east not in self.front.halo
                    and east in self.grid.get_neighbors(self.position)
                    and self.home[east] < self.home[self.position]
                ):
                    self.path = None
                    return east, "home"
        if a.slot and self.age >= 2 and self.plan_config.get("lane"):
            return super().propose(policy, forbidden | (self.neighbors - {self.position, a.face}))
        if self.plan_config.get("patience") and self.position == a.face and a.slot:
            if self.distance_to_fire(self.position) >= 4 and self.position not in forbidden:
                if any(
                    abs(y - self.position[0]) + abs(x - self.position[1]) == 1 for y, x in forbidden
                ):
                    return self.position, "wait"
        if a.slot and self.plan_config.get("fill_straight") and self.parcel:
            return super().propose(policy, forbidden)
        if not self.plan_config["steering"] or self.position == a.face or self.cut:
            return super().propose(policy, forbidden)
        # Reduce turns only when the whole witness is clear of the fire.
        _, _, p = itinerary(self.grid, self.position, a.face, self.heading)
        if p[0] not in forbidden and self.front.halo.isdisjoint(p):
            self.path = None
            return p[0], "go" if a.slot else "home"
        return super().propose(policy, forbidden)

    def actions(self, claimed=()):
        options = super().actions(claimed)
        if self.plan_config.get("efficiency") and self.mode != "queue" and self.value:
            threshold = self.plan_config["efficiency"]
            options = [
                a
                for a in options
                if not a.slot
                or a.value >= threshold * (self.costs[a.slot][1] - self.home[self.position])
            ]
            if not options:
                self.costs[None] = self.estimate(self.exit, 0)
                return [self.return_action()]
        if (
            self.plan_config.get("resupply")
            and self.mode == "fill"
            and self.home[self.position] <= 12
            and self.run.memory.cartons
        ):
            offers = [
                a
                for a in options
                if a.slot
                and a.steps + a.lift + a.home - self.home[self.position]
                <= self.plan_config["resupply"]
            ]
            if not offers:
                self.costs[None] = self.estimate(self.exit, 0)
                return [self.return_action()]
        if self.plan_config.get("patience") and self.mode == "queue" and self.tick >= 10:
            options = [
                a
                for a in options
                if not a.slot
                or a.slot in self.case.incoming
                or self.margins[a.slot] >= self.plan_config["minimum_slack"]
            ]
            if not options:
                self.costs[None] = self.estimate(self.exit, 0)
                return [self.return_action()]
        if self.mode != "queue" or not self.plan_config["cut"]:
            return options
        cutoff = self.plan_config["cut"]
        remaining = self.distance_to_fire(self.exit)
        if self.tick < 10 or remaining > 10:
            return options
        safe = [a for a in options if not a.slot or self.margins[a.slot] >= cutoff]
        if safe:
            return safe
        self.costs[None] = self.estimate(self.exit, 0)
        return [self.return_action()]


class GateDispatch(EcoDispatch):
    def step(self, case, t, fleet, live, entering):
        if self.cfg.get("lane"):
            positions = {p.position for p in live}
            for r in fleet:
                r.neighbors = positions
        super().step(case, t, fleet, live, entering)

    def capacity(self, case, t, fleet, live, distance):
        cap = super().capacity(case, t, fleet, live, distance)
        if self.cfg.get("finish") and distance >= 5:
            finishing = any(
                r.parcel
                and r.goal
                and r.goal.slot
                and abs(r.position[0] - r.goal.face[0]) + abs(r.position[1] - r.goal.face[1]) <= 4
                for r in live
            )
            if finishing:
                cap = max(cap, sum(bool(r.goal and r.goal.slot) for r in live))
        return cap

    def reward_state(self, r):
        return (
            super().reward_state(r)
            + 0.8 * r.delivered
            + 1.5 * r.filled
            - 0.45 * (r.busy + r.turn_cost)
            - 0.6 * r.waits
        )

    def assignment_features(self, r, actions, est, x):
        x = super().assignment_features(r, actions, est, x)
        door = r.distance_to_fire(r.exit)
        history = r.case.frame(max(0, r.tick - 8))
        growth = (len(r.burned) - len(history)) / 8
        extra = []
        for a, (_, value, _, count, detour) in zip(actions, est):
            fill = int(a.slot in r.case.incoming)
            turns, need = r.costs[a.slot]
            window = r.margins.get(a.slot, 0)
            efficiency = a.value / (8 + max(0, need - r.home[r.position]))
            pressure = need / (6 * max(1, door))
            extra.append(
                [
                    min(2, growth),
                    pressure,
                    fill * pressure,
                    fill * count / (2 + detour),
                    fill / (1 + a.steps / 12),
                    min(2, window / 35) * efficiency,
                    turns / (1 + need),
                    a.value / (8 + max(0, window)),
                ]
            )
        return np.column_stack((x, extra))

    def adjust_bids(self, r, actions, est, x, bids, distance):
        bids = super().adjust_bids(r, actions, est, x, bids, distance)
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            turns, need = r.costs[a.slot]
            extra = max(0, need - r.home[r.position])
            bids[i] += self.cfg["density_o"] * (a.value / (8 + extra) - 0.12 * turns)
            bids[i] += self.cfg["urgent_o"] * x[i, 77]
            if a.slot in r.case.incoming:
                bids[i] += self.cfg["access"] * (x[i, 73] + x[i, 74])
        return bids
