"""Use spatially distinct escape corridors in a corner exposed to a cascade."""

import numpy as np

from src.planners.rl_dqn.flow import graph
from src.planners.rl_dqn.horizon import manhattan, straight, travel_ticks
from src.planners.rl_dqn.side_aisle import SideAisle, SideDispatch


class ReturnWindow(SideAisle):
    """Try a second route only when 5AC.14 rejects a stop.

    Work backwards from the dock over strictly decreasing BFS levels.
    A cell can be entered up to the earlier of its own fire deadline and
    the latest deadline on its best successor minus time to traverse.
    This is a forecast, not a safety certificate against random fire.
    """

    def refresh(self):
        if self.tick != self.last_tick:
            self.spine = {}
            self.cutoffs = {}
        super().refresh()

    def passage_deadline(self, q):
        if q == self.exit:
            return 1000
        if q in self.cutoffs:
            return self.cutoffs[q]
        d = int(self.front.field[q])
        if d < 3 or q in self.danger:
            return -1000
        # Connected volatile racks can all activate at the first ignition.
        # Treat every remaining rack as affected by that same wave.
        factor = self.plan_config["pace15"]
        t = d * factor
        for a in self.case.goods:
            if a not in self.burned:
                t = min(
                    t, (self.rack_gap - 1) * (factor - 0.6) + max(0, manhattan(a, q) - 2) * factor
                )
        self.cutoffs[q] = t
        return t

    def latest_return(self, q):
        if q == self.exit:
            return 1000
        if q in self.spine:
            return self.spine[q]
        deadline = self.passage_deadline(q)
        if deadline < 0:
            return deadline
        # A step takes 2/3 tick at full speed. Reserve more time on
        # the two top lanes for crossing pedestrians and missed boosts.
        wait = 0.82 if q[0] <= 2 else 0.75
        if q in self.neighbors and q != self.position:
            wait += 1
        best = max(
            self.latest_return(u) for u in graph(self.grid)[q] if self.home[u] < self.home[q]
        )
        self.spine[q] = min(deadline, best - wait)
        return self.spine[q]

    def margin(self, face, lift):
        normal = super().margin(face, lift)
        if normal >= 2 or self.door < 7 or face in self.danger:
            return normal
        active = self.goal and self.goal.slot and self.goal.face == face
        t = self.tick
        h = self.home[face]
        here = self.home[self.position]
        f = self.plan_config
        if not active and (t >= 26 or h > f["max15"] or t >= 9 and h > here + 5 and h > 15):
            return normal
        y, x = self.origin
        east = self.exit[1] - x
        path = straight(self.grid, self.position, face, self.heading)[2]
        service = travel_ticks(len(path)) + lift
        finish = t + service + travel_ticks(h)
        if not active:
            if finish > 46 or t >= 13 and h > here + 3:
                return normal
            if face[1] < x and finish - travel_ticks(east) + self.congestion(1, x) > 4.1 * y:
                return normal
            if face[0] > y and finish - travel_ticks(y) + self.congestion(0, y) > 3.9 * east:
                return normal
            if face[1] < x and h >= 22 and y <= 7:
                return normal
            gap = f["initial_gap"]
            # The dock has a single traversable neighbor. Bound time
            # since the original alarm even if no spread has been seen.
            if f["choke"]:
                if face[1] < self.exit[1] - 4:
                    if finish - travel_ticks(4) + self.congestion(1, self.exit[1] - 4) > 3.25 * (
                        gap - 1
                    ):
                        return normal
                if finish > 3.0 * (gap - 1) + 4:
                    return normal
                if h >= 10 and self.neighbors and self.mode == "queue":
                    return normal
            if f["compact"] and east <= 5 and face[1] < x:
                if finish - travel_ticks(east) > 3.0 * (gap - 1) + 3:
                    return normal
            if not f["compact"]:
                if (
                    h >= 20
                    and face[1] < x
                    and (self.tick >= 8 or y <= 6 or self.top <= 5)
                    and finish - travel_ticks(east) > 3.75 * y
                ):
                    return normal
                if (
                    min(a[0] for a in self.case.goods) <= 4
                    and self.rack_gap <= 7
                    and h >= 15
                    and face[1] < max(a[1] for a in self.case.goods)
                    and self.tick > 6
                ):
                    return normal
                if face[0] > y and east <= 5 and finish - travel_ticks(y) >= 3 * east:
                    return normal
        left = self.latest_return(face) - service
        if left < (1 if active else 2.5) or any(
            self.passage_deadline(q) <= travel_ticks(i) for i, q in enumerate(path, 1)
        ):
            return normal
        return max(2, left)


class WindowDispatch(SideDispatch):
    """Estimate the cost of committing a second robot to the same exit."""

    def assignment_features(self, r, actions, est, x):
        base = super().assignment_features(r, actions, est, x)
        extra = np.zeros((len(actions), 8))
        r.refresh()
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            group = r.plans[a.slot]
            delay = travel_ticks(a.steps) + a.lift
            slack = r.latest_return(a.face) - delay
            energy = max(1, r.costs[a.slot][1] - r.costs[None][1])
            tail = sum(r.case.items[s][1] for s in group.tail)
            fill = a.slot in r.case.incoming
            detour = max(0, group.detour)
            extra[i] = [
                np.clip(slack / 30, -1, 1),
                np.clip((slack - travel_ticks(detour)) / 30, -1, 1),
                float(self.cfg["compact"]),
                float(r.mode == "queue" and slack < 4),
                float(fill and tail > 0) * min(2, tail / (detour + 5)),
                float(not fill) * min(2, a.value / (energy + 1)),
                float(base[i, 168]) * np.clip((slack - 2) / 12, 0, 1),
                float(r.mode != "queue" and r.home[r.position] >= a.home) * a.value / 50,
            ]
        return np.column_stack((base, extra))

    def reward_state(self, r):
        mana = r.busy + r.turn_cost + len(r.boosts)
        return (
            42 * r.delivered
            + 84 * r.filled
            + 63 * r.extra_units
            + 40 * r.relay_units
            - 38 * mana
            - 690 * r.empty_count
            - 23000 * (r.mode in ("burn", "empty", "off"))
        )


class DockWindow(ReturnWindow):
    """Require clearance on the way through a volatile cluster near the dock.

    An ignition two cells below the upper aisle can still propagate north
    before the robot makes it back. This test also applies to stops that
    passed the legacy margin. An active trip is re-evaluated by the
    moving-front checks instead of restarting the clock.
    """

    def margin(self, face, lift):
        self.refresh()
        if not (self.goal and self.goal.slot and self.goal.face == face):
            for y, x in self.case.goods:
                east = self.exit[1] - x
                if east > 4 or y > 4 or face[1] >= x:
                    continue
                trip = straight(self.grid, self.position, face, self.heading)[2]
                crossing = (
                    self.tick
                    + travel_ticks(len(trip))
                    + lift
                    + travel_ticks(self.home[face])
                    - travel_ticks(east)
                    + self.congestion(1, x)
                )
                close = 3.25 * (self.plan_config["initial_gap"] - 1) + 3 * max(0, y - 2)
                if crossing > close:
                    return -1000
        return super().margin(face, lift)
