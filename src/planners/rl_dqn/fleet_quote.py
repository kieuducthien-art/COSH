"""Price near-term peer opportunities and recover short pickups with a return path."""

from functools import lru_cache
from src.planners.rl_dqn.rolling_return import graph, straight, travel_ticks
from src.core.heuristics import manhattan
from src.planners.rl_dqn.peer_cost import incremental


def partner(r, p, a):
    """Effective extra cost if a busy peer serves this request after its current lift."""
    if not (p.goal and p.goal.slot and p.run.pick.basket.free) or p is r:
        return None
    if p.goal.slot not in r.case.incoming and p.run.pick.basket.free < 2:
        return None
    if r.distance_to_fire(p.goal.face) < 4 or p.goal.face in r.danger:
        return None
    _, h, walk = straight(r.grid, p.position, p.goal.face, p.heading)
    eta = travel_ticks(len(walk)) + max(0, p.goal.lift - p.lifting)
    if eta > 14 or r.tick + eta > 25:
        return None
    best = None
    for face in r.layout.faces(a.slot):
        if manhattan(face, p.goal.face) + p.home[face] - p.home[p.goal.face] > 16:
            continue
        extra, total, leg = incremental(p, p.goal.face, h, face, a.lift)
        duration = travel_ticks(len(leg)) + a.lift + eta
        if (
            duration > r.margins[a.slot] + travel_ticks(a.steps) + a.lift - 2
            or p.mana < total + eta * 1.5 + 14
        ):
            continue
        if (
            r.front.field[face] < 4
            or face in r.danger
            or not r.danger.isdisjoint(leg)
            or any(r.front.field[q] < 3 for q in leg)
        ):
            continue
        cost = extra + 0.6 * eta + max(0, duration - travel_ticks(a.steps) - a.lift)
        if best is None or cost < best:
            best = cost
    return best


def launch_credit(r, a, risk, pressure):
    """Minimum advantage over waiting, using the first lift and its optional suffix."""
    if r.tick > 6 or r.case.incoming:
        return None
    group = r.plans[a.slot]
    cost = r.costs[a.slot][1]
    more = sum(r.case.items[v][1] for v in group.tail)
    net = a.value + 0.8 * more - 0.8 * (cost + group.detour)
    slack = r.margins[a.slot]
    credit = []
    if risk < 0.26 and a.fire >= 5 and pressure >= 13 and slack >= 4:
        if (
            net >= 0
            and cost <= 54
            or (net >= -4 and cost <= 45 and a.value >= 32 and pressure >= 16)
        ):
            credit.append(2 + 0.55 * net)
    if cost <= 34 and a.value >= cost * 0.98 and a.fire >= 3 and risk <= 0.56 and slack >= 3:
        credit.append(1 + 0.2 * (a.value - cost))
    if (
        r.tick <= 5
        and cost <= 48
        and a.value >= cost * 0.86
        and a.fire >= 3
        and risk < 0.48
        and slack >= 3
    ):
        credit.append(1 + 0.35 * (a.value - 0.89 * cost))
    if (
        r.tick <= 5
        and a.fire >= 5
        and cost <= 60
        and more
        and cost + group.detour <= 74
        and a.value + 0.72 * more > 0.74 * (cost + group.detour)
        and risk <= 0.21
    ):
        credit.append(3)
    if cost <= 47 and a.value >= 30 and slack >= 6 and risk <= 0.47 and a.fire >= 4:
        credit.append(2)
    if r.tick <= 5 and cost <= 51 and a.value >= 37 and slack >= 6 and risk < 0.24 and a.fire >= 4:
        credit.append(1)
    if cost <= 39 and a.value >= 30 and slack >= 4 and risk <= 0.28 and a.fire >= 4:
        credit.append(1)
    if (
        getattr(r, "revised_quote", False)
        and pressure >= 16
        and a.fire >= 5
        and cost <= 54
        and risk <= 0.24
        and slack >= 6
        and a.value + 0.75 * more >= 0.71 * (cost + group.detour)
    ):
        credit.append(1.5)
    return max(credit, default=None)


class FleetQuote:
    def adjust_bids(self, r, actions, est, x, bids, distance):
        scores = super().adjust_bids(r, actions, est, x, bids, distance)
        wait = next((scores[i] for i, a in enumerate(actions) if not a.slot), 0.0)
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            if r.mode == "queue":
                ceiling, risk = (44, 0.16) if getattr(r, "revised_quote", False) else (43, 0.15)
                if a.slot in r.case.incoming and r.costs[a.slot][1] >= ceiling and x[i, 260] > risk:
                    scores[i] = min(scores[i], wait - 1)
                if (
                    a.slot in r.case.incoming
                    and scores[i] > wait
                    and not (r.gap <= 4 and a.home >= 20)
                ):
                    plan = r.plans[a.slot]
                    more = sum(r.case.items[v][1] for v in plan.tail)
                    scores[i] += 0.45 * max(0, more - 1.7 * plan.detour)
                extra = launch_credit(r, a, x[i, 260], distance)
                if extra is not None:
                    scores[i] = max(scores[i], wait + extra)
                continue
            cost = r.costs[a.slot][1] - r.costs[None][1]
            if cost <= 12 and a.value >= max(8, 0.8 * cost) and a.fire >= 4:
                scores[i] = max(scores[i], wait + 2 + a.value - cost)
            if cost >= 14 and cost > a.value * 1.12 and not r.plans[a.slot].tail:
                scores[i] = min(scores[i], wait - 1)
            if r.case.incoming and cost >= 6 and scores[i] > wait:
                # This is a soft deferral. Slot availability is checked again at the next auction.
                threshold = 3 if a.value >= 36 and cost <= 16 else 2
                if any(
                    (v := partner(r, p, a)) is not None and v + threshold < cost for p in self.fleet
                ):
                    scores[i] = min(scores[i], wait - 1)
        return scores


def near_dock_stock(dock, goods):
    """A short ignition chain can sever the shared last stretch of the return route."""
    return any(manhattan(dock, g) <= 9 for g in goods)


def opportunity(r, face, lift):
    """Latest safe departure at a pickup along any decreasing BFS route to the dock."""
    wide = getattr(r, "extended_window", False) and not (r.top <= 3 and r.gap <= 7)
    if (
        r.mode == "queue"
        or r.parcel
        or r.cut
        or r.tick < 3
        or r.tick > 42
        or (r.door < 8 and (r.door < 6 or r.home[face] > 10))
        or r.home[face] > (28 if wide else 24)
    ):
        return -1000
    if (
        r.rack_gap <= 5
        and r.plan_config["initial_gap"] - r.rack_gap >= 3
        and any(
            (y <= 5 and face[1] < x) or (r.exit[1] - x <= 5 and face[0] > y)
            for y, x in r.case.goods
        )
    ):
        return -1000
    revised = getattr(r, "revised_quote", False)
    imminent = (
        not revised
        or r.rack_gap <= 3
        or (r.plan_config["initial_gap"] - r.rack_gap >= 2 and r.home[face] >= 10)
    )
    if (
        imminent
        and r.rack_gap <= 4
        and any(
            (y <= 3 and face[1] < x) or (r.exit[1] - x <= 3 and face[0] > y)
            for y, x in r.case.goods
        )
    ):
        return -1000
    if r.front.field[face] < 3 or r.front.field[r.position] <= 2:
        return -1000
    leg = straight(r.grid, r.position, face, r.heading)[2]
    length = lift + len(leg)
    extra = length + r.home[face] - r.home[r.position]
    if extra > (28 if wide else 26) or length > (21 if wide else 20):
        return -1000
    if extra > 26 and (
        near_dock_stock(r.exit, r.case.goods)
        or (r.top <= 5 and face[1] < r.origin[1] and r.rack_gap <= 5)
    ):
        return -1000
    # Do not extend the eastern crossing late in a loaded trip.
    if (
        wide
        and r.home[face] > 24
        and r.value
        and r.tick >= 22
        and r.gap <= 6
        and face[0] > r.origin[0]
    ):
        return -1000
    if r.gap <= 5 and face[0] > r.origin[0] and r.home[face] >= 16:
        return -1000
    if (
        r.top <= 4
        and r.value
        and face[1] < r.origin[1]
        and r.home[face] >= 20
        and r.home[face] > r.home[r.position] + 2
    ):
        return -1000
    if r.top <= 3 and face[1] < r.origin[1] and r.home[face] >= 14:
        return -1000
    if r.top <= 3 and r.gap <= 6 and r.home[face] > 12:
        return -1000
    if r.tick >= 23 and r.home[face] > max(12, r.home[r.position] + 5):
        return -1000
    if r.rack_gap <= 2 and min(manhattan(face, p) for p in r.case.goods) <= 4:
        return -1000

    primary_pace = 6.35 if revised else 6.05
    shelf_pace = 5.5 if revised and r.rack_gap >= 5 else 5.1

    def cell(q):
        primary = r.front.field[q]
        if primary < 3:
            return -1000
        dist = min(manhattan(q, p) for p in r.case.goods)
        if dist <= 2 and r.rack_gap <= 3:
            return -1000
        return min(
            primary_pace * (primary - 1), shelf_pace * (r.rack_gap - 1) + 5.65 * max(0, dist - 3)
        )

    if any(cell(q) < travel_ticks(i) + 2 for i, q in enumerate(leg, 1)):
        return -1000

    @lru_cache(None)
    def latest(q):
        if q == r.exit:
            return 1000
        here = cell(q)
        if here < 0:
            return here
        return min(here, max(latest(u) for u in graph(r.grid)[q] if r.home[u] < r.home[q]) - 0.71)

    return latest(face) - travel_ticks(len(leg)) - lift


def blocked_west(r, face, lift):
    """Check the top aisle before another lift with cargo already aboard."""
    if r.tick < 10 or r.rack_gap > 7 or r.mode == "queue" or not r.value or r.home[face] < 14:
        return False
    if r.goal and r.goal.slot and r.goal.face == face:
        return False
    length = len(straight(r.grid, r.position, face, r.heading)[2])
    remaining = travel_ticks(length) + lift + travel_ticks(r.home[face])
    return any(
        fy <= 3
        and face[1] <= fx
        and remaining - travel_ticks(max(0, r.exit[1] - fx - 2)) + 4 > 3.55 * (r.rack_gap - 1)
        for fy, fx in r.case.goods
    )


def exposed_east(r, face):
    """A rapidly advancing edge or a blocked corridor can invalidate a late lift."""
    speed = r.right - max(x for y, x in r.case.frame(max(0, r.tick - 6)))
    if r.door > 10 or speed < 1:
        return False
    return r.gap <= 5 or any(r.front.field[q] < 2 for q in straight(r.grid, face, r.exit, None)[2])


def closing_east(r, face, lift):
    """A new stop south of the fire must leave time to cross the shrinking east aisle."""
    if (
        r.mode == "queue"
        or r.tick < 9
        or r.gap > 5
        or face[0] <= r.origin[0]
        or r.home[face] < 20
        or (r.goal and r.goal.slot and r.goal.face == face)
    ):
        return False
    advance = r.exit[1] - r.origin[1] - r.gap
    if advance < 4:
        return False
    walk = len(straight(r.grid, r.position, face, r.heading)[2])
    crossing = (
        travel_ticks(walk)
        + lift
        + travel_ticks(r.home[face])
        - travel_ticks(max(0, r.origin[0] - 2))
    )
    return crossing + 3 >= 3.4 * r.gap
