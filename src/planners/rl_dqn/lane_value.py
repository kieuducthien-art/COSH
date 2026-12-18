"""5AC.8: price the remaining lane and per-order energy in a three-robot fleet."""

import numpy as np
from src.planners.rl_dqn.flow import straight
from src.core.heuristics import manhattan
from src.planners.rl_dqn.window import WindowVehicle, WindowDispatch
from src.planners.rl_dqn.cadence import travel_ticks
from src.planners.rl_dqn.corridor import reverse_path


class LaneVehicle(WindowVehicle):
    def margin(self, face, lift):
        existing = super().margin(face, lift)
        cfg = self.plan_config
        if existing >= 2 or not cfg.get("edge") or self.door < 7:
            return existing
        home = self.home[face]
        if home > cfg.get("reach8", 24) or self.distance_to_fire(face) < 3:
            return existing
        active = self.goal and self.goal.slot and self.goal.face == face
        length = self.home[self.position]
        # Avoid a second commitment behind a volatile top shelf, even after a stockout.
        if (
            self.rack_gap <= 7
            and self.tick >= 5
            and (home > 13 or self.rack_gap <= 4 or not cfg.get("release8"))
            and any(
                py <= 3 and px >= self.exit[1] - 12 and face[1] < px for py, px in self.case.goods
            )
        ):
            return existing
        if (
            face[1] < self.origin[1]
            and self.top <= 5
            and home >= 15
            and self.tick >= 5
            and (not cfg.get("release8") or self.tick >= 8 or not active)
        ):
            return existing
        if not active:
            if self.tick > 20 and home > 10:
                return existing
            if self.tick >= 6 and home > length + 6 and home >= 20:
                return existing
            if self.tick >= 13 and home >= 17 and home > length - 4:
                return existing
            if self.tick >= 12 and self.mode == "queue" and home >= 13:
                return existing
        y, x = self.origin
        north = face[1] < x
        east = face[0] > y
        walk = straight(self.grid, self.position, face, self.heading)[2]
        duration = travel_ticks(len(walk)) + lift
        full = duration + travel_ticks(home)
        if self.rack_gap <= 4 and any(manhattan(face, p) <= 4 for p in self.case.goods):
            return existing
        # A nearby job can finish on its own edge, provided the front and
        # the entire explosive cluster are still on the far side.
        if cfg.get("release8") and active and home <= 14 and self.rack_gap >= 5 and duration <= 7:
            top = face[0] <= self.top - 2 and self.top >= 6 and self.gap >= 4 and home <= 13
            right = (
                self.gap >= 6
                and face[1] >= self.right + 2
                and (not east or full - travel_ticks(y) < 3.3 * self.gap)
            )
            if (top or right) and all(
                py >= 4
                or face[1] >= px
                or full - travel_ticks(self.exit[1] - px) + 2 < 3.6 * (self.rack_gap - 1)
                for py, px in self.case.goods
            ):
                if all(self.front.field[q] >= 3 and q not in self.danger for q in walk):
                    return 4
        if north and self.top <= 4 and home >= 12 and self.tick >= 9:
            return existing
        if home >= 15 and self.tick >= 12 and self.gap <= 7 and east:
            return existing
        if north and self.top <= 5 and full - travel_ticks(self.gap) + 2 > 3.2 * self.top:
            return existing
        if east and self.gap <= 7 and full - travel_ticks(y) > 3.45 * self.gap:
            return existing
        if home >= 17 and self.tick >= 9 and self.gap <= 6 and east:
            return existing
        if self.rack_gap < 4 and any(manhattan(face, p) <= 5 for p in self.case.goods):
            return existing
        for py, px in self.case.goods:
            if (
                py <= 4
                and face[1] <= px
                and full - travel_ticks(self.exit[1] - px) + 1
                > cfg["edge"] * (self.rack_gap - 1) + 3 * max(0, py - 2)
            ):
                return existing
            if (
                px >= self.exit[1] - 4
                and face[0] > py
                and full - travel_ticks(py) + 1
                > cfg["edge"] * (self.rack_gap - 1) + 3 * max(0, self.exit[1] - 2 - px)
            ):
                return existing
        if north and full - travel_ticks(self.gap) + 2 > 5 * self.top:
            return existing
        if east and full - travel_ticks(y) + 2 > 5 * self.gap:
            return existing
        pace = cfg.get("pace8", 6.8)

        def ok(path, elapsed):
            return (
                path is not None
                and self.danger.isdisjoint(path)
                and all(
                    self.front.field[q] >= 3
                    and pace * self.front.field[q] >= elapsed + travel_ticks(t) + 1
                    for t, q in enumerate(path, 1)
                )
            )

        if not ok(walk, 0) and not ok(reverse_path(self.grid, self.position, face), 0):
            return existing
        back = straight(self.grid, face, self.exit, None)[2]
        if not ok(back, duration) and not ok(reverse_path(self.grid, face, self.exit), duration):
            return existing
        return 7


class LaneDispatch(WindowDispatch):
    """Use a shared Q estimate of lane pressure and the energy saved by each bundle."""

    def reward_state(self, r):
        mana = r.busy + r.turn_cost + len(r.boosts)
        return (
            36 * r.delivered
            + 72 * r.filled
            + 50 * r.extra_units
            - 24 * mana
            - 450 * r.empty_count
            - 15000 * (r.mode in ("burn", "off", "empty"))
        )

    def assignment_features(self, r, actions, est, x):
        original = super().assignment_features(r, actions, est, x)
        features = np.zeros((len(actions), 12))
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            plan = r.plans[a.slot]
            cost = max(0, r.costs[a.slot][1] - r.costs[None][1] + plan.detour)
            gain = a.value + sum(r.case.items[s][1] for s in plan.tail)
            nearest = min((manhattan(a.face, p) for p in r.case.goods), default=30)
            time = travel_ticks(a.steps) + a.lift + travel_ticks(a.home)
            dx = r.exit[1] - a.face[1]
            # Only current observations and registered shelf locations.
            features[i] = [
                max(-1, min(1, (gain - 0.8 * cost) / 60)),
                min(1, gain / (15 + cost) / 2),
                min(1, max(0, plan.saved) / 70),
                min(1, nearest / 10),
                min(1, max(0, r.rack_gap - 1) / 10),
                float(a.home <= 13 and not plan.tail and r.mode == "queue"),
                float(a.face[1] < r.origin[1] and r.top <= 5),
                float(a.face[0] > r.origin[0] and r.gap <= 7),
                min(1, dx / 25),
                min(1, a.face[0] / 25),
                min(1, time / 40),
                float(a.slot in self.claims),
            ]
        return np.column_stack((original, features))

    def adjust_bids(self, r, actions, est, x, bids, distance):
        scores = super().adjust_bids(r, actions, est, x, bids, distance)
        if r.mode == "queue" and not r.case.incoming:
            for i, a in enumerate(actions):
                if not a.slot:
                    continue
                if (
                    a.home <= 13
                    and not r.plans[a.slot].tail
                    and a.steps + a.lift >= 5
                    and r.tick < self.cfg["delay3"]
                    and r.door >= 12
                ):
                    if a.value >= self.cfg.get("fast8", 28) and a.value >= r.costs[a.slot][1]:
                        # Undo the 8 + 50 near-solo delay in GroupDispatch.
                        scores[i] += 58
        if r.mode == "queue" and r.case.incoming:
            for i, a in enumerate(actions):
                if a.slot not in r.case.incoming:
                    continue
                # discount long and hazardous lifts
                danger = max(0, 6 - a.fire) + max(0, a.home - 14) * 0.22
                if a.face[1] < r.origin[1] and r.top <= 5:
                    danger += 2
                if a.face[0] > r.origin[0] and r.gap <= 6:
                    danger += 1.5
                if r.rack_gap <= 6 and any(manhattan(a.face, p) <= 3 for p in r.case.goods):
                    danger += 1.5
                scores[i] -= self.cfg.get("cut8", 2) * danger
                # additional quality preference for short, low lift work
                scores[i] += max(0, 13 - a.home) * self.cfg.get("cheap8", 1)
        return scores


class ProtectedLaneVehicle(LaneVehicle):
    """Deployment guards are applied after training, also to the frozen control."""

    def margin(self, face, lift):
        base = super().margin(face, lift)
        if base < 2:
            return base
        home = self.home[face]
        active = self.goal and self.goal.slot and self.goal.face == face
        if (
            self.top <= 4
            and self.position[1] < self.origin[1]
            and self.home[self.position] >= 14
            and not active
            and self.tick >= 12
        ):
            return -1000
        if face[1] < self.origin[1] and self.top <= 5 and home >= 17 and not active:
            service = (
                travel_ticks(len(straight(self.grid, self.position, face, self.heading)[2])) + lift
            )
            if service + travel_ticks(max(0, home - self.gap)) + 2 > 3.5 * self.top:
                return -1000
        if home < 14 or active:
            return base
        length = self.home[self.position]
        y, x = self.origin
        east = face[0] > y
        if self.tick >= 5 and home >= 24 and length <= 10 and self.rack_gap <= 8:
            return -1000
        if self.tick >= 16 and length >= 17 and home >= 17:
            service = (
                travel_ticks(len(straight(self.grid, self.position, face, self.heading)[2])) + lift
            )
            if service > 6:
                return -1000
        if east:
            if (
                self.tick >= 5
                and self.gap <= 7
                and home >= 18
                and face[1] <= x + 2
                and home > length - 4
            ):
                return -1000
            if (
                self.rack_gap <= 7
                and home >= 16
                and any(py <= 3 and px >= self.exit[1] - 4 for py, px in self.case.goods)
            ):
                return -1000
        return base


class DockLaneVehicle(ProtectedLaneVehicle):
    """Screen commitments before leaving the dock in mixed, exposed shifts."""

    def margin(self, face, lift):
        base = super().margin(face, lift)
        if (
            base < 2
            and self.goal
            and self.goal.slot
            and self.goal.face == face
            and self.home[face] <= 13
            and self.door >= 7
            and self.distance_to_fire(face) >= 3
            and self.rack_gap >= 4
        ):
            walk = straight(self.grid, self.position, face, self.heading)[2]
            time = travel_ticks(len(walk)) + lift
            if (
                time <= 5
                and self.top >= 5
                and self.gap >= 4
                and not any(p in self.danger for p in walk)
                and all(self.front.field[p] >= 3 for p in walk)
            ):
                if all(
                    face[1] >= px
                    or py >= 4
                    or time + travel_ticks(self.home[face]) - travel_ticks(self.exit[1] - px) + 1
                    <= 3.5 * (self.rack_gap - 1)
                    for py, px in self.case.goods
                ):
                    if self.rack_gap > 4 or min(manhattan(g, face) for g in self.case.goods) > 3:
                        return 4
        if base < 2:
            return base
        if self.mode != "queue":
            return base
        cfg = self.plan_config
        home = self.home[face]
        work = travel_ticks(home) + lift
        y, x = self.origin
        for py, px in self.case.goods:
            # Will be subject to a stricter corridor test as soon as it clears the dock.
            if (
                py <= 3
                and px >= self.exit[1] - 12
                and face[1] < px
                and home > 13
                and self.rack_gap <= cfg["ahead8"]
            ):
                if WindowVehicle.margin(self, face, lift) < 2:
                    return -1000
            if (
                py <= 3
                and px >= self.exit[1] - 12
                and face[1] < px
                and self.rack_gap <= 6
                and home >= 12
            ):
                if work + travel_ticks(home) - travel_ticks(self.exit[1] - px) > 3.4 * (
                    self.rack_gap - 1
                ):
                    return -1000
        if (
            self.tick < 5
            and face[1] < x
            and self.top <= 5
            and home >= 15
            and self.rack_gap < 9
            and WindowVehicle.margin(self, face, lift) < 2
        ):
            return -1000
        return base
