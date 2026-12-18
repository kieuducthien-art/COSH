"""5AC.7. Check the remaining crossing time on each leg before dispatch and service."""

from src.core.heuristics import manhattan
from src.planners.rl_dqn.flow import straight
from src.planners.rl_dqn.short_route import ShortVehicle
from src.planners.rl_dqn.cadence import travel_ticks
from src.planners.rl_dqn.crossing_time import BurstClearance, DetourDispatch, RetryRoute


class WindowVehicle(BurstClearance, RetryRoute, ShortVehicle):
    cross_limit = 15

    def margin(self, face, lift):
        existing = super().margin(face, lift)
        cfg = self.plan_config
        home = self.home[face]
        active = self.goal and self.goal.slot and self.goal.face == face
        y, x = self.origin
        north = face[1] < x
        east = face[0] > y
        # Even a positive inherited margin can miss a crossing after a burst.
        length = self.home[self.position]
        walk = straight(self.grid, self.position, face, self.heading)[2]
        duration = travel_ticks(len(walk)) + lift
        full = duration + travel_ticks(home)
        if not active:
            if home > 26 and any(py <= 4 and px >= self.exit[1] - 12 for py, px in self.case.goods):
                return -1000
            if self.tick >= 6 and home >= 24 and length <= 14:
                return -1000
            if (
                east
                and self.gap <= 6
                and self.tick >= 10
                and home >= 18
                and length >= 10
                and home >= length - 3
            ):
                return -1000
            if (
                east
                and self.tick >= 19
                and self.gap <= 7
                and home >= 14
                and length >= 17
                and duration > 6
            ):
                return -1000
            if self.tick >= 25 and (self.top <= 1 or self.gap <= 3) and home >= 7:
                return -1000
            if (
                self.rack_gap <= 7
                and self.tick >= 7
                and any(
                    py <= 3 and px >= self.exit[1] - 12 and face[1] < px and home >= length - 3
                    for py, px in self.case.goods
                )
            ):
                return -1000
        if (
            north
            and self.top <= 4
            and home >= 12
            and 9 <= self.tick <= 11
            and full - travel_ticks(self.gap) + 2 > 3.1 * self.top
        ):
            return -1000
        if (
            self.rack_gap <= 7
            and self.tick >= 7
            and north
            and any(
                py <= 4
                and px >= self.exit[1] - 10
                and face[1] < px
                and full - travel_ticks(self.exit[1] - px) > 3 * (self.rack_gap - 1)
                for py, px in self.case.goods
            )
        ):
            return -1000
        if self.rack_gap <= 9:
            if (
                self.tick >= 15
                and self.rack_gap <= 4
                and any(manhattan(face, p) <= 4 for p in self.case.goods)
            ):
                return -1000
            if any(
                py <= 3
                and px >= self.exit[1] - 12
                and face[1] < px
                and full - travel_ticks(self.exit[1] - px) + 1 > 3.25 * (self.rack_gap - 1)
                for py, px in self.case.goods
            ):
                return -1000
        if (
            self.tick >= 11
            and north
            and self.top <= 4
            and home >= 11
            and full - travel_ticks(self.gap) + 1 > 3.5 * self.top
        ):
            return -1000
        if (
            self.tick >= 8
            and not active
            and north
            and self.top <= 5
            and home > length
            and home >= 12
            and full - travel_ticks(self.gap) + 2 > 3.25 * self.top
        ):
            return -1000
        if (
            east
            and self.gap <= 7
            and home >= 15
            and self.tick >= 5
            and full - travel_ticks(y) > 3.45 * self.gap
        ):
            return -1000
        if (
            self.tick >= 12
            and east
            and self.position[1] < x
            and self.position[0] < y
            and home >= 16
            and not active
        ):
            return -1000
        if not active and home > cfg["span6"]:
            return -1000
        # Re-evaluate a lift about to finish separately from a new departure.
        if (
            active
            and duration <= 3
            and self.door >= 8
            and self.distance_to_fire(face) >= 3
            and home <= 17
            and self.rack_gap >= 4
        ):
            if (
                self.gap >= 6
                and face[1] >= self.right + 2
                and all(p not in self.danger for p in walk)
            ):
                return max(existing, 4)
            if face[0] <= self.top - 3 and self.top >= 6 and home <= 15:
                return max(existing, 4)
        # Short work on the dock side of the visible front can stay on its own flank.
        if self.door >= 7 and self.distance_to_fire(face) >= 3 and home <= 15 and duration <= 13:
            if (
                self.top >= 6
                and face[0] <= self.top - 2
                and self.gap >= 5
                and (
                    self.rack_gap >= 6
                    or all(py >= 6 or face[1] > px + 2 for py, px in self.case.goods)
                )
                and (not north or full - travel_ticks(self.gap) <= 3.65 * self.top)
            ):
                if all(self.front.field[p] >= 3 and p not in self.danger for p in walk):
                    return max(6, existing)
            if (
                face[1] >= self.right + 2
                and self.gap >= 6
                and (
                    self.rack_gap >= 6
                    or all(px < self.exit[1] - 7 or face[0] < py - 2 for py, px in self.case.goods)
                )
                and (not east or full - travel_ticks(y) <= 3.55 * self.gap)
            ):
                if all(self.front.field[p] >= 3 and p not in self.danger for p in walk):
                    return max(6, existing)
        if existing >= 2:
            return existing
        if self.door < 7 or self.distance_to_fire(face) < 3:
            return existing
        return self.retry_route(face, lift, existing, active)

    def propose(self, policy, forbidden):
        self.refresh()
        a = self.goal
        p = self.position
        if not a or self.cut or p == a.face:
            return super().propose(policy, forbidden)
        path = straight(self.grid, p, a.face, self.heading)[2]
        q = path[0]
        if (
            q not in forbidden
            and q not in self.neighbors
            and self.tick > getattr(self, "detour_until", -1)
            and self.front.halo.isdisjoint(path)
            and self.danger.isdisjoint(path)
        ):
            # The first move must clear the current & next pedestrian cells.
            # Do not detour from a clear lane on mere proximity.
            if all(manhattan(person, q) > 1 for person in self.case.people[self.tick + 1]) and (
                a.slot or self.home[p] < 10 or min(self.front.field[cell] for cell in path) >= 4
            ):
                self.path = None
                return q, "go" if a.slot else "home"
        return super().propose(policy, forbidden)


class WindowDispatch(DetourDispatch):
    """Retain donor pricing and discount solo trips exposed during service."""

    def adjust_bids(self, r, actions, est, x, bids, distance):
        result = super().adjust_bids(r, actions, est, x, bids, distance)
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            gain = r.costs[a.slot][1] - r.costs[None][1]
            if r.mode == "queue":
                if a.slot in r.case.incoming:
                    risk = max(0, 5 - a.fire + 0.15 * a.lift + 0.07 * a.home)
                    result[i] -= 0.5 * risk
                elif not r.plans[a.slot].tail and a.fire <= 4 and r.tick > 6:
                    result[i] -= 10
            elif a.fire <= 4 and gain > 9:
                result[i] -= 0.9
            elif a.home > 19 and gain > 24 and r.tick >= 10:
                result[i] -= 6
        return result
