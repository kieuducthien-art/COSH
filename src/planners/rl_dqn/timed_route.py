"""Return windows, handoff costs and short waits in free space for 5AC.27."""

from functools import lru_cache

from src.core.heuristics import manhattan
from src.planners.rl_dqn.flow import forecast, graph, straight
from src.planners.rl_dqn.cadence import travel_ticks
from src.simulation.pedestrians import nearby


def finish_fill(r, face, lift):
    """Only complete an ongoing replenishment near the dock, with a timed exit."""
    if (
        not r.parcel
        or not r.goal
        or r.goal.face != face
        or r.mode == "queue"
        or r.tick > 25
        or r.door < 8
        or r.home[face] > 17
        or r.front.field[r.position] < 3
        or r.front.field[face] < 3
        or r.cut
    ):
        return False
    if r.rack_gap < 4 and any(
        (face[1] < x and y <= 4) or (face[0] > y and x >= r.exit[1] - 4) for y, x in r.case.goods
    ):
        return False
    if r.top <= 3 and face[1] < r.origin[1] or r.gap <= 4 and face[0] > r.origin[0]:
        return False
    leg = straight(r.grid, r.position, face, r.heading)[2]
    work = travel_ticks(len(leg)) + lift
    if work > 10:
        return False

    def limit(q):
        if q == r.exit:
            return 1000
        if r.front.field[q] < 3 or q in r.danger:
            return -1000
        shelf = min(manhattan(q, p) for p in r.case.goods)
        return min(5.5 * (r.front.field[q] - 1), 4.6 * (r.rack_gap - 1) + 5.2 * max(0, shelf - 3))

    if any(limit(q) < travel_ticks(i) + 2 for i, q in enumerate(leg, 1)):
        return False

    @lru_cache(None)
    def deadline(q):
        if q == r.exit:
            return 1000
        here = limit(q)
        if here < 0:
            return here
        return min(here, max(deadline(u) for u in graph(r.grid)[q] if r.home[u] < r.home[q]) - 0.73)

    return deadline(face) >= work + 1


def can_pause(r, step, mode, forbidden):
    """Never trade an emergency detour for a cheaper wait."""
    p = r.position
    a = r.goal
    if (
        not a
        or mode not in ("go", "home")
        or p == a.face
        or r.cut
        or r.detouring
        or r.pocket is not None
        or r.door < 8
        or r.front.field[p] < 5
        or step == p
        or r.age
        or p in forbidden
        or r.tick < 3
    ):
        return False
    if r.home[p] > 14 and r.rack_gap <= 7:
        return False
    path = straight(r.grid, p, a.face, r.heading)[2]
    if step == path[0] or len(straight(r.grid, step, a.face, None)[2]) < len(path):
        return False
    if any(f[1] == "wait" for f in r.frames[-2:]):
        return False
    seen = nearby(p, r.case.people[r.tick])
    if seen and any(p in f for f in forecast(r.case, r.tick, seen)[:3]):
        return False
    return r.clear_leg(path) or (
        (a.slot or r.home[p] <= 14) and r.clear_leg(path[: 4 if len(path) > 8 else 2])
    )


class TimedRoute:
    extended_window = True

    def margin(self, face, lift):
        slack = super().margin(face, lift)
        if (
            self.mode != "queue"
            and self.value
            and self.tick >= 18
            and (not self.goal or self.goal.face != face)
        ):
            # Preserve the crossing when both main aisles are narrowing, or
            # a late task would take the robot back next to volatile stock.
            if (
                self.top <= 3
                and self.gap <= 7
                and self.home[self.position] >= 20
                and face[0] > self.origin[0]
                and self.home[face] >= 18
            ):
                return -1000
            if (
                self.rack_gap <= 5
                and self.home[self.position] >= 18
                and min(manhattan(face, g) for g in self.case.goods) <= 2
            ):
                return -1000
        if slack < 2 and finish_fill(self, face, lift):
            return 2
        return slack

    def propose(self, policy, forbidden):
        step, mode = super().propose(policy, forbidden)
        if can_pause(self, step, mode, forbidden):
            self.path = None
            return self.position, "wait"
        return step, mode


class TimedPrice:
    def adjust_bids(self, r, actions, est, x, bids, distance):
        z = super().adjust_bids(r, actions, est, x, bids, distance)
        wait = next((z[i] for i, a in enumerate(actions) if not a.slot), 0.0)
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            cost = r.costs[a.slot][1] - r.costs[None][1]
            if r.mode == "queue" and a.slot in r.case.incoming:
                if cost >= 29 and 2 < r.margins[a.slot] < 6.5 and x[i, 260] > 0.22:
                    z[i] = min(z[i], wait - 1)
            elif (
                r.mode != "queue"
                and a.value < 0.91 * cost
                and cost >= 14
                and not r.plans[a.slot].tail
            ):
                z[i] = min(z[i], wait - 1)
        return z
