"""5AC.16. Price additional pickups on the eastern return route."""

from src.planners.rl_dqn.horizon import manhattan, straight, travel_ticks
from src.planners.rl_dqn.return_window import DockWindow, WindowDispatch


class EastReturn(DockWindow):
    """Estimate time to cross the ignition row before the east aisle closes.

    Keep the dock veto on every new order. Outside compact corners, also
    test the east route when the normal shortest-route guard rejects a stop.
    All deadlines are estimates from current or initial observations.
    """

    def margin(self, face, lift):
        self.refresh()
        c = self.plan_config
        y, x = self.origin
        east = self.exit[1] - x
        h = self.home[face]
        new = not (self.goal and self.goal.slot and self.goal.face == face)
        # The northern corridor may close behind a long or late pickup.
        far = h >= 23 and face[0] <= y and y <= 7
        late = self.tick >= 3 and h >= 14 and y <= 6
        if new and face[1] < x and (far or late):
            eta = (
                self.tick
                + travel_ticks(len(straight(self.grid, self.position, face, self.heading)[2]))
                + lift
                + travel_ticks(h)
            )
            if eta - travel_ticks(east) > (3.9 if far else 4.1) * y:
                return -1000
        old = super().margin(face, lift)
        if old >= 2:
            return old
        if (
            face[0] <= y
            or face[1] < x - 6
            or c["compact"]
            or self.door <= 6
            or self.distance_to_fire(face) < 4
            or face in self.danger
        ):
            return old
        active = not new
        t = self.tick
        route = straight(self.grid, self.position, face, self.heading)[2]
        if not self.danger.isdisjoint(route) or any(self.front.field[z] < 3 for z in route):
            return old
        work = travel_ticks(len(route)) + lift
        finish = work + travel_ticks(h)
        if not active and (
            t + finish > 62
            or t > 28
            or h > 38
            or self.home[self.position] > h + 3
            and t >= 22
            and work >= 9
        ):
            return old
        if east <= 7 and not active and t + finish - travel_ticks(y) > 3.75 * east:
            return old
        if face[1] < x and (face[0] - y <= 4 or h >= 36 or east <= 8):
            return old
        if (
            t >= 7
            and east <= 8
            and self.gap < east
            and not active
            and finish - travel_ticks(y) > 3.9 * self.gap
        ):
            return old
        if t >= 11 and self.gap <= 6 and not active and h > self.home[self.position] + 3:
            return old
        eta = finish - travel_ticks(y)
        offset = 0 if active else 2
        pace = c["pace16"]
        if east == 8:
            pace = min(pace, 4.75)
        if self.gap <= 6:
            pace = min(pace, 4.1)
        congestion = self.congestion(0, y)
        room = min(pace * self.gap - eta, pace * east - t - eta, 65 - t - finish)
        # A cascade may jump two cells toward the aisle in one tick.
        for sy, sx in self.case.goods:
            if sy >= face[0]:
                continue
            g = self.exit[1] - sx
            if g <= 4:
                limit = (self.rack_gap - 1) * 3.35 + max(0, g - 2) * 3.7
                room = min(room, limit - finish + travel_ticks(sy))
            elif g <= 9:
                limit = (
                    min(4.35 * (self.rack_gap - 1), 4.35 * (c["initial_gap"] - 1) - t)
                    + max(0, g - 2) * 4.5
                )
                room = min(room, limit - finish + travel_ticks(sy))
        if room < offset + congestion:
            return old
        return max(2, room - congestion)


class EastAuction(WindowDispatch):
    """Combine the frozen assignment Q with incremental trip and relay costs."""

    def adjust_bids(self, r, actions, est, x, bids, distance):
        result = super().adjust_bids(r, actions, est, x, bids, distance)
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            fill = a.slot in r.case.incoming
            extra = r.costs[a.slot][1] - r.costs[None][1]
            group = r.plans[a.slot]
            if r.mode == "queue":
                if fill:
                    if a.home <= 11:
                        result[i] += (12 - a.home) * 1.4
                    if not group.tail and a.fire <= 4 and a.home >= 13:
                        result[i] -= 8
                    if group.tail and group.detour <= 16:
                        result[i] += 3
                elif not group.tail:
                    if r.tick < 10 and a.home <= 16:
                        result[i] -= 20
                    if a.home >= 14 and a.value < 25:
                        result[i] -= 12
                    if extra > a.value:
                        result[i] -= min(18, 1.4 * (extra - a.value))
                    if a.home > 14 and extra > a.value * 1.13:
                        result[i] -= 10
                if group.tail and group.detour > 10:
                    result[i] -= 0.23 * (group.detour - 10)
            if r.mode == "queue" and group.tail:
                result[i] += self.cfg["gain16"] * len(group.tail)
            if r.mode != "queue":
                if x[i, 168] and extra <= a.value:
                    result[i] += min(5, max(0, x[i, 178] * 20))
                if extra <= 12:
                    result[i] += 6 * x[i, 249]
                if a.slot in r.intended:
                    result[i] += 3
                if r.productive and extra > 15 and a.value >= 25:
                    result[i] += max(0, min(10, a.value - extra))
        return result


class NarrowReturn(DockWindow):
    """Recheck late southbound orders, even after switching from a top-aisle task."""

    def margin(self, face, lift):
        self.refresh()
        y, x = self.origin
        east = self.exit[1] - x
        active = self.goal and self.goal.slot and self.goal.face == face
        if (
            not active
            and east <= 8
            and self.tick >= 4
            and self.position[0] <= 2
            and face[0] > y
            and self.home[face] >= 14
        ):
            path = straight(self.grid, self.position, face, self.heading)[2]
            crossing = (
                self.tick
                + travel_ticks(len(path))
                + lift
                + travel_ticks(self.home[face])
                - travel_ticks(y)
            )
            if crossing + self.congestion(0, y) > 3.4 * east:
                return -1000
        return super().margin(face, lift)


class EastCrossing:
    """Screen a proposed trip before either route can accept it.

    A nearby ignition can seal the lane below the fire. Until the
    vehicle clears the fire row, allow for missed boosts and yielding.
    """

    def margin(self, face, lift):
        self.refresh()
        active = self.goal and self.goal.slot and self.goal.face == face
        y, x = self.origin
        east = self.exit[1] - x
        mode = self.plan_config["screen"]
        if mode == "local" and not active:
            # Avoid late reassignment into a potential blast footprint.
            gap = self.plan_config["initial_gap"]
            if (
                gap <= 7
                and self.tick >= 6
                and any(manhattan(face, q) <= 3 for q in self.case.goods)
            ):
                approach = straight(self.grid, self.position, face, self.heading)[2]
                if self.tick + travel_ticks(len(approach)) + lift + 3 >= 3.1 * (gap - 1):
                    return -1000
            # Keep ordinary routes on medium-width aisles. In open
            # aisles, screen only extensions once a vehicle has left.
            narrow = east <= 7 and gap <= 6
            extension = (
                east >= 9 and self.tick >= 12 and self.home[face] > self.home[self.position] + 3
            )
            if not (narrow or extension):
                return super().margin(face, lift)
        if not active and face[0] > y:
            path = straight(self.grid, self.position, face, self.heading)[2]
            work = travel_ticks(len(path)) + lift
            finish = self.tick + work + travel_ticks(self.home[face])
            crossing = finish - travel_ticks(y) + self.congestion(0, y)
            gap = self.plan_config["initial_gap"]
            if east <= 7 and gap <= 6 and (crossing > 2.3 * east or face[0] >= y + 3):
                return -1000
            if (
                self.tick >= (12 if mode == "flex" else 9)
                and self.home[face] > self.home[self.position] + 3
                and crossing > 3.85 * east
            ):
                return -1000
            if (
                (mode != "flex" or self.tick >= 8)
                and self.home[face] >= 24
                and crossing > 4.0 * east
            ):
                return -1000
            if gap <= 7 and any(manhattan(face, q) <= 2 for q in self.case.goods):
                if self.tick + work + 3 >= 3.1 * (gap - 1):
                    return -1000
        return super().margin(face, lift)


class ScreenedEast(EastCrossing, EastReturn):
    pass


class ScreenedNarrow(EastCrossing, NarrowReturn):
    pass


class ScreenedDock(EastCrossing, DockWindow):
    pass
