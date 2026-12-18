"""5AC.5: test a short route against the observed fire front and explosive stock."""

from src.planners.rl_dqn.cadence import travel_ticks
from src.planners.rl_dqn.corridor import reverse_path
from src.planners.rl_dqn.groups import GroupVehicle, GroupDispatch
from src.core.heuristics import manhattan
from src.planners.rl_dqn.flow import straight


def witness(r, start, end, elapsed):
    """Require one complete path. A different route may be needed next tick."""
    paths = (straight(r.grid, start, end, None)[2], reverse_path(r.grid, start, end))
    for path in paths:
        if path is None:
            continue
        for step, cell in enumerate(path, 1):
            gap = r.front.field[cell]
            if (
                cell in r.danger
                or gap < 3
                or r.plan_config["pace5"] * (gap - 1) < elapsed + travel_ticks(step) + 1
            ):
                break
        else:
            return True
    return False


class ShortVehicle(GroupVehicle):
    """Recover short trips rejected by a rectangular fire estimate."""

    def margin(self, face, lift):
        base = super().margin(face, lift)
        if base >= 2:
            return base
        active = self.goal and self.goal.slot and self.goal.face == face
        home = self.home[face]
        if self.door <= 6 or home > 15 or self.distance_to_fire(face) < 3:
            return base
        if (
            not active
            and self.mode != "queue"
            and home >= self.home[self.position]
            and self.tick > 10
        ):
            return base
        y, x = self.origin
        north = face[1] < x
        east = face[0] > y
        if north and east or (north and self.top <= 4) or (east and self.gap <= 5):
            return base
        work = travel_ticks(len(straight(self.grid, self.position, face, None)[2])) + lift
        span = work + travel_ticks(home)
        if self.rack_gap <= 10:
            for py, px in self.case.goods:
                if (
                    (py <= 4 and face[1] <= px)
                    or (px > 114 and face[0] >= py)
                    or manhattan(face, (py, px)) <= 4
                ) and span > 3.7 * (self.rack_gap - 1):
                    return base
        if east and span - travel_ticks(y) > 3.25 * self.gap:
            return base
        if north and span - travel_ticks(self.gap) > 3.25 * self.top:
            return base
        if witness(self, self.position, face, 0) and witness(self, face, self.exit, work):
            return 5
        return base


class ShortDispatch(GroupDispatch):
    def capacity(self, case, t, fleet, live, distance):
        cap = super().capacity(case, t, fleet, live, distance)
        if distance >= 8:
            # Keep active commitments when there is clearance at the gate.
            # Low-energy and per-vehicle fire checks can still cancel a job.
            cap = max(cap, sum(1 for r in live if r.goal and r.goal.slot))
        return cap
