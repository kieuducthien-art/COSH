"""Check the time to clear the two edge aisles before adding a pickup to a trip."""

from src.core.heuristics import manhattan
from src.planners.rl_dqn.window import WindowVehicle
from src.planners.rl_dqn.cadence import travel_ticks
from src.planners.rl_dqn.flow import straight
from src.planners.rl_dqn.corridor import reverse_path
from src.planners.rl_dqn.lane_value import LaneDispatch, DockLaneVehicle, ProtectedLaneVehicle

REJECT = -1000


def within_window(field, danger, path, exit_cell, pace, elapsed):
    """Test a whole path. Do not splice safe parts from different paths."""
    if path is None or not danger.isdisjoint(path):
        return False
    return all(
        field[p] >= 3 and pace * field[p] >= elapsed + travel_ticks(i) + 1
        for i, p in enumerate(path, 1)
        if p != exit_cell
    )


def clear_edge(r, face, full, rate, north):
    """Deadline to cross the ignition axis, then each potentially explosive shelf."""
    if north:
        if full - travel_ticks(r.gap) + 1 > rate * r.top:
            return False
    elif full - travel_ticks(r.origin[0]) + 1 > rate * r.gap:
        return False
    if r.rack_gap >= 11:
        return True
    for y, x in r.case.goods:
        dx = r.exit[1] - x
        if north and face[1] < x:
            if full - travel_ticks(dx) + 1 > rate * (r.rack_gap - 1 + max(0, y - 2)):
                return False
        if not north and face[0] > y:
            if full - travel_ticks(y) + 1 > rate * (r.rack_gap - 1 + max(0, dx - 2)):
                return False
    return True


class EarlyClearance:
    """Budget the lane crossing at departure, including lift, yield and exit time."""

    def margin(self, face, lift):
        base = super().margin(face, lift)
        if base < 2 or self.mode != "queue" or not self.case.incoming:
            return base
        y, x = self.origin
        home = self.home[face]
        crossing = 2 * travel_ticks(home) + lift + 2
        # Do not count on full speed under the westbound pedestrian track.
        if (
            face[1] < x
            and self.top <= 6
            and self.gap <= 7
            and home >= 18
            and crossing - travel_ticks(self.gap) > 4.2 * self.top
        ):
            return REJECT
        if face[0] > y and self.gap <= 5 and crossing - travel_ticks(y) > 3.0 * self.gap:
            return REJECT
        if self.rack_gap <= 5 and self.gap <= 7 and any(py <= 2 for py, px in self.case.goods):
            for py, px in self.case.goods:
                if (
                    px >= self.exit[1] - 4
                    and face[0] > py
                    and crossing - travel_ticks(py) > 3.8 * (self.rack_gap - 1)
                ):
                    return REJECT
        return base


class BurstBuffer:
    """Keep the return lane a cell beyond a pending radius-two blast when possible."""

    def margin(self, face, lift):
        margin = super().margin(face, lift)
        if margin < 2 or self.plan_config.get("pre_review"):
            return margin
        if self.goal and self.goal.slot and self.goal.face == face:
            return margin
        y, x = self.origin
        home = self.home[face]
        # When a shelf empties, do not extend the failed trip through a closing aisle.
        if self.events and self.events[-1][1] == "lost" and self.mode != "queue":
            if self.rack_gap <= 5 and any(
                py <= 4 and face[1] < px and self.position[1] >= px - 1
                for py, px in self.case.goods
            ):
                return REJECT
        if self.mode == "queue":
            if self.top <= 6 and face[1] < x and face[0] > y and home >= 26:
                return REJECT
            crossing = 2 * travel_ticks(home) + lift + 2
            if self.gap <= 8 and self.rack_gap <= 5:
                for py, px in self.case.goods:
                    if (
                        py <= 3
                        and px >= self.exit[1] - 4
                        and face[0] > py
                        and crossing - travel_ticks(py) > 3.8 * (self.rack_gap - 1)
                    ):
                        return REJECT
        return margin

    def propose(self, policy, forbidden):
        q, mode = super().propose(policy, forbidden)
        if mode != "home" or not self.goal or self.goal.slot or self.rack_gap > 4:
            return q, mode
        y, x = self.position
        right = max(px for py, px in self.case.goods)
        bottom = max(py for py, px in self.case.goods)
        # A northbound return must clear the exposed column before the turn.
        # Never steer west-side evacuees back across the cluster.
        if x <= right or x > right + 3 or y <= bottom or self.exit[1] - right < 5 or q[1] > x:
            return q, mode
        side = (y, x + 1)
        if (
            not self.grid.is_walkable(side)
            or side in forbidden
            or side in self.neighbors
            or self.home[side] >= self.home[self.position]
            or self.distance_to_fire(side) < 3
        ):
            return q, mode
        if any(manhattan(side, p) <= 1 for p in self.case.people[self.tick + 1]):
            return q, mode
        self.path = None
        return side, mode


class DockReturn(EarlyClearance, BurstBuffer, DockLaneVehicle):
    pass


class PickReturn(BurstBuffer, ProtectedLaneVehicle):
    pass


class WindowReturn(EarlyClearance, BurstBuffer, WindowVehicle):
    pass


class InitialBoundary(DockLaneVehicle):
    """Try an edge passage after the 5AC.8 bid would otherwise be rejected."""

    def wide_edge(self, face, active, home, start, work, full, walk):
        if (
            self.door < 8
            or self.rack_gap < 4
            or self.distance_to_fire(face) < 4
            or self.tick > 30
            or home > 30
        ):
            return False
        limit = self.plan_config["stop9"]
        if not active:
            if self.tick >= limit and home >= start + 4:
                return False
            if self.tick >= limit + 4 and home >= start - 2:
                return False
            if home > start + 15 and self.tick > 7:
                return False
            if start >= 13 and work > 12:
                return False
        y, x = self.origin
        south = (
            face[0] > y
            and self.gap >= 8
            and face[1] >= x - 2
            and (face[1] >= self.right + 3 or face[0] >= y + 6)
        )
        west = (
            face[1] < x
            and self.top >= 7
            and face[0] <= y + 1
            and (face[0] <= self.top - 3 or face[1] <= x - 6)
        )
        if south and any(
            px >= self.exit[1] - 5 and face[0] >= py - 2 for py, px in self.case.goods
        ):
            return False
        if west and any(py <= 4 and face[1] <= px + 2 for py, px in self.case.goods):
            return False
        rate = self.plan_config["flank9"]
        return (
            south
            and full - travel_ticks(y) + 2 <= rate * self.gap
            or west
            and full - travel_ticks(self.gap) + 3 <= (rate - 0.45) * self.top
        ) and all(self.front.field[p] >= 3 and p not in self.danger for p in walk)

    def crosses_in_time(self, face, home, start, work, full, active):
        y, x = self.origin
        north = face[1] < x
        east = face[0] > y
        rate = self.plan_config["gate9"] + (0.5 if active else 0)
        nsafe = clear_edge(self, face, full, rate, True)
        esafe = clear_edge(self, face, full, rate, False)
        via_east = east and esafe and self.gap >= 7 and face[0] >= y + 3
        via_north = north and nsafe and self.top >= 7 and face[1] <= x - 3 and face[0] <= y + 5
        if (north and not nsafe and not via_east) or (east and not esafe and not via_north):
            return False
        if home < 15:
            return True
        if not active and self.tick >= 9 and home >= 17 and home >= start + 4:
            return False
        if self.tick >= 6 and home >= 17 and east and self.gap <= 6:
            return False
        if (
            not active
            and self.tick >= 8
            and self.rack_gap <= 7
            and any(
                py <= 3 and px >= self.exit[1] - 12 and face[1] < px for py, px in self.case.goods
            )
        ):
            return False
        if (
            north
            and self.top <= 5
            and full - travel_ticks(self.gap) + 1 > 3.55 * self.top
            and not via_east
        ):
            return False
        if (
            east
            and self.gap <= 6
            and full - travel_ticks(y) + 1 > 3.55 * self.gap
            and not via_north
        ):
            return False
        if self.rack_gap <= 8:
            for py, px in self.case.goods:
                if (
                    py <= 3
                    and px >= self.exit[1] - 12
                    and face[1] < px
                    and full - travel_ticks(self.exit[1] - px) + 1 > 3.7 * (self.rack_gap - 1)
                ):
                    return False
                if (
                    px >= self.exit[1] - 4
                    and face[0] > py
                    and full - travel_ticks(py) + 2 > 3.75 * (self.rack_gap - 1)
                ):
                    return False
        if north and self.tick >= 9 and self.top <= 4 and home > 18 and work >= 4:
            return False
        return True

    def margin(self, face, lift):
        self.refresh()
        home = self.home[face]
        active = self.goal and self.goal.slot and self.goal.face == face
        if not active:
            y, x = self.origin
            # Re-entering after a first trip can put the vehicle behind the entire cluster.
            if (
                self.tick >= 9
                and self.rack_gap <= 6
                and home >= 10
                and self.mode == "queue"
                and any(
                    (px >= self.exit[1] - 4 and face[0] > py) or (py <= 3 and face[1] < px)
                    for py, px in self.case.goods
                )
            ):
                return REJECT
            # Do not commit to a stop beyond both crossing points with a narrow exit.
            if (
                home >= 20
                and face[1] < x
                and face[0] > y
                and self.gap <= 7
                and self.rack_gap <= 9
                and any(py <= 3 for py, px in self.case.goods)
            ):
                return REJECT
        base = (
            super().margin(face, lift)
            if self.case.incoming
            else ProtectedLaneVehicle.margin(self, face, lift)
        )
        if base >= 2:
            return base
        cfg = self.plan_config
        if self.door <= 5 or home > cfg["reach9"] or self.distance_to_fire(face) < 3:
            return REJECT
        start = self.home[self.position]
        walk = straight(self.grid, self.position, face, self.heading)[2]
        work = travel_ticks(len(walk)) + lift
        full = work + travel_ticks(home)
        if self.wide_edge(face, active, home, start, work, full, walk):
            return 18
        if not active:
            if self.mode == "queue" and self.tick >= 7 and home >= 20:
                return REJECT
            if (
                self.tick >= 12
                and home >= 18
                and (home > start + 3 or self.tick >= 19 and home >= start)
            ):
                return REJECT
            if self.tick >= 17 and home > start + 4 and home > 10:
                return REJECT
            if self.tick > 10 and home >= 19 and work > 9:
                return REJECT
        if face in self.danger or not self.crosses_in_time(face, home, start, work, full, active):
            return REJECT
        pace = cfg["pace9"] + (1 if active else 0)

        def safe(path, elapsed):
            return within_window(self.front.field, self.danger, path, self.exit, pace, elapsed)

        if not safe(walk, 0) and not safe(reverse_path(self.grid, self.position, face), 0):
            return REJECT
        path = straight(self.grid, face, self.exit, None)[2]
        if not safe(path, work) and not safe(reverse_path(self.grid, face, self.exit), work):
            return REJECT
        # A score for comparing alternatives, not a guaranteed number of ticks.
        return 25


class BoundaryVehicle(EarlyClearance, BurstBuffer, InitialBoundary):
    pass


class BoundaryDispatch(LaneDispatch):
    def adjust_bids(self, r, actions, est, x, bids, distance):
        score = super().adjust_bids(r, actions, est, x, bids, distance)
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            tail = r.plans[a.slot].tail
            need = r.costs[a.slot][1] - r.costs[None][1]
            if r.mode == "queue":
                if a.slot in r.case.incoming:
                    score[i] += self.cfg["fbonus"] * sum(r.case.items[q][1] for q in tail)
                elif not r.case.incoming:
                    if tail:
                        score[i] += self.cfg["bbonus"] * len(tail)
                    if a.home >= 24 and not tail:
                        score[i] -= 4
            elif need <= 8:
                score[i] += 6
            if r.mode == "queue" and a.slot in r.case.incoming and not tail:
                score[i] -= self.cfg["solo9"] * max(0, need - 26)
            if r.mode == "queue" and not r.case.incoming and not tail:
                score[i] -= self.cfg["deep9"] * max(0, need - 23)
        return score
